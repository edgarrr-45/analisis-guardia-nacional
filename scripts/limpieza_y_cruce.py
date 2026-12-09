"""Limpieza y cruce de datos: Infraestructura de la Guardia Nacional (INEGI CNSPF 2026, cierre 2025) e incidencia delictiva por entidad (SESNSP 2025)."""

import csv
import sqlite3
from collections import defaultdict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
REFERENCE_DIR = BASE_DIR / "data" / "reference"
CLEAN_DIR = BASE_DIR / "data" / "clean"

MESES = [
    "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
    "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre",
]


def cargar_poblacion_2020() -> dict[int, int]:
    """Carga la población estatal oficial (INEGI - Censo de Población y Vivienda 2020)."""
    poblacion = {}
    ruta = REFERENCE_DIR / "poblacion_inegi_2020.csv"
    with open(ruta, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            poblacion[int(row["cve_ent"])] = int(row["poblacion_2020"])
    return poblacion


def cargar_incidencia_2025() -> dict[int, dict]:
    """Carga y agrega víctimas del fuero común 2025 por entidad federativa."""
    totales = defaultdict(lambda: {"entidad": "", "victimas": 0, "homicidios": 0})
    ruta = RAW_DIR / "IDVFC_NM_dic25.csv"
    with open(ruta, encoding="latin1", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row["Año"] != "2025":
                continue
            cve = int(row["Clave_Ent"])
            suma_anual = sum(int(float(row[m] or 0)) for m in MESES)
            totales[cve]["entidad"] = row["Entidad"]
            totales[cve]["victimas"] += suma_anual
            if row["Subtipo de delito"] == "Homicidio doloso":
                totales[cve]["homicidios"] += suma_anual
    return totales


def cargar_infraestructura_gn() -> dict[int, int]:
    """Cuenta unidades de infraestructura de la GN en funcionamiento por entidad (cierre 2025)."""
    conteo = defaultdict(int)
    ruta = RAW_DIR / "infraestructura" / "conjunto_de_datos" / "m1s1p1cp1_cnspf2026.csv"
    with open(ruta, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                cve = int(row["cve_ent"])
                conteo[cve] += 1
            except (ValueError, TypeError):
                continue
    return conteo


def main() -> None:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    poblacion = cargar_poblacion_2020()
    incidencia = cargar_incidencia_2025()
    infra = cargar_infraestructura_gn()

    if set(incidencia.keys()) != set(poblacion.keys()):
        raise ValueError("Las claves de entidad en SESNSP no coinciden con las 32 entidades de poblacion_inegi_2020.csv.")
    if not set(infra.keys()).issubset(set(poblacion.keys())):
        extras = set(infra.keys()) - set(poblacion.keys())
        raise ValueError(f"Claves de entidad inesperadas en CNSPF: {sorted(extras)}")

    filas = []
    for cve, datos in incidencia.items():
        pob = poblacion[cve]
        victimas = datos["victimas"]
        homicidios = datos["homicidios"]
        unidades = infra.get(cve, 0)
        filas.append({
            "cve_ent": cve,
            "entidad": datos["entidad"],
            "poblacion_2020": pob,
            "total_victimas_2025": victimas,
            "homicidios_dolosos_2025": homicidios,
            "unidades_gn": unidades,
            "tasa_victimas_100k": round(victimas / pob * 100_000, 2),
            "tasa_homicidios_100k": round(homicidios / pob * 100_000, 2),
            "unidades_gn_100k": round(unidades / pob * 100_000, 2),
            "victimas_por_unidad_gn": round(victimas / unidades, 1) if unidades else None,
        })

    filas.sort(key=lambda x: x["total_victimas_2025"] / x["poblacion_2020"], reverse=True)

    csv_out = CLEAN_DIR / "despliegue_vs_incidencia_2025.csv"
    columnas = list(filas[0].keys())
    with open(csv_out, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columnas)
        writer.writeheader()
        writer.writerows(filas)

    db_out = CLEAN_DIR / "guardia_nacional.db"
    with sqlite3.connect(db_out) as conn:
        conn.execute("DROP TABLE IF EXISTS despliegue_estatal_2025")
        conn.execute("""
            CREATE TABLE despliegue_estatal_2025 (
                cve_ent INTEGER PRIMARY KEY,
                entidad TEXT,
                poblacion_2020 INTEGER,
                total_victimas_2025 INTEGER,
                homicidios_dolosos_2025 INTEGER,
                unidades_gn INTEGER,
                tasa_victimas_100k REAL,
                tasa_homicidios_100k REAL,
                unidades_gn_100k REAL,
                victimas_por_unidad_gn REAL
            )
        """)
        conn.executemany(
            f"INSERT INTO despliegue_estatal_2025 VALUES ({','.join('?' for _ in columnas)})",
            [tuple(r[c] for c in columnas) for r in filas],
        )

    print(f"Guardado: {csv_out} ({len(filas)} entidades)")
    print(f"Base SQLite: {db_out}\n")
    print("Top 5 entidades por tasa de víctimas registradas (por 100k hab):")
    for r in filas[:5]:
        print(
            f"  {r['entidad']:20s} | Víctimas/100k: {r['tasa_victimas_100k']:6.2f} "
            f"| Unidades GN: {r['unidades_gn']:3d} | Unidades/100k: {r['unidades_gn_100k']:.2f}"
        )


if __name__ == "__main__":
    main()
