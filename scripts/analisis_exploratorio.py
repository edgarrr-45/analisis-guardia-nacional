"""Análisis exploratorio: Infraestructura de la Guardia Nacional e incidencia delictiva por entidad (2025)."""

import csv
import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import spearmanr

BASE_DIR = Path(__file__).resolve().parent.parent
CLEAN_CSV = BASE_DIR / "data" / "clean" / "despliegue_vs_incidencia_2025.csv"
DB_PATH = BASE_DIR / "data" / "clean" / "guardia_nacional.db"
SQL_PATH = BASE_DIR / "sql" / "consultas.sql"
FIGURES_DIR = BASE_DIR / "figures"
RESULTS_DIR = BASE_DIR / "results"


def cargar_datos_estatales(ruta_csv: Path) -> list[dict]:
    """Carga la tabla limpia estatal y calcula tasas exactas sin redondeo previo."""
    filas = []
    with open(ruta_csv, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            pob = int(row["poblacion_2020"])
            victimas = int(row["total_victimas_2025"])
            homicidios = int(row["homicidios_dolosos_2025"])
            unidades = int(row["unidades_gn"])
            filas.append({
                "cve_ent": int(row["cve_ent"]),
                "entidad": row["entidad"],
                "poblacion_2020": pob,
                "total_victimas_2025": victimas,
                "homicidios_dolosos_2025": homicidios,
                "unidades_gn": unidades,
                "tasa_victimas_100k": float(row["tasa_victimas_100k"]),
                "tasa_homicidios_100k": float(row["tasa_homicidios_100k"]),
                "unidades_gn_100k": float(row["unidades_gn_100k"]),
                "tasa_victimas_exacta": victimas / pob * 100_000,
                "tasa_homicidios_exacta": homicidios / pob * 100_000,
                "unidades_gn_exacta": unidades / pob * 100_000,
                "victimas_por_unidad_gn": (
                    float(row["victimas_por_unidad_gn"])
                    if row["victimas_por_unidad_gn"]
                    else None
                ),
            })
    return filas


def calcular_umbrales(filas: list[dict]) -> dict[str, float]:
    """Calcula umbrales nacionales ponderados y promedios simples estatales."""
    n = len(filas)
    pob_total = sum(r["poblacion_2020"] for r in filas)
    victimas_total = sum(r["total_victimas_2025"] for r in filas)
    homicidios_total = sum(r["homicidios_dolosos_2025"] for r in filas)
    unidades_total = sum(r["unidades_gn"] for r in filas)

    return {
        "n_entidades": n,
        "poblacion_total": pob_total,
        "victimas_total": victimas_total,
        "homicidios_total": homicidios_total,
        "unidades_total": unidades_total,
        "tasa_victimas_nacional": victimas_total / pob_total * 100_000,
        "tasa_homicidios_nacional": homicidios_total / pob_total * 100_000,
        "unidades_gn_nacional": unidades_total / pob_total * 100_000,
        "tasa_victimas_simple": sum(r["tasa_victimas_exacta"] for r in filas) / n,
        "tasa_homicidios_simple": sum(r["tasa_homicidios_exacta"] for r in filas) / n,
        "unidades_gn_simple": sum(r["unidades_gn_exacta"] for r in filas) / n,
    }


def filtrar_entidades(
    filas: list[dict], umbral_victimas: float, umbral_unidades: float
) -> list[dict]:
    """Retorna entidades con tasa de víctimas superior y densidad inferior al umbral."""
    seleccion = [
        r for r in filas
        if r["tasa_victimas_exacta"] > umbral_victimas
        and r["unidades_gn_exacta"] < umbral_unidades
    ]
    return sorted(seleccion, key=lambda r: r["tasa_victimas_exacta"], reverse=True)


def calcular_spearman(filas: list[dict]) -> dict[str, dict[str, float | int]]:
    """Calcula correlaciones de rango de Spearman sobre tasas exactas (n = 32)."""
    unidades = [r["unidades_gn_exacta"] for r in filas]
    victimas = [r["tasa_victimas_exacta"] for r in filas]
    homicidios = [r["tasa_homicidios_exacta"] for r in filas]

    res_victimas = spearmanr(victimas, unidades)
    res_homicidios = spearmanr(homicidios, unidades)

    return {
        "victimas_vs_unidades": {
            "rho": float(res_victimas.statistic),
            "p_valor": float(res_victimas.pvalue),
            "n": len(filas),
        },
        "homicidios_vs_unidades": {
            "rho": float(res_homicidios.statistic),
            "p_valor": float(res_homicidios.pvalue),
            "n": len(filas),
        },
    }


def guardar_resumen_csv(
    ruta_salida: Path,
    umbrales: dict[str, float],
    lista_nacional: list[dict],
    lista_simple: list[dict],
    cambios: list[str],
    correlaciones: dict[str, dict[str, float | int]],
) -> None:
    """Guarda todas las métricas numéricas resumidas en results/resumen_resultados.csv."""
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)
    registros = [
        ("n_entidades", f"{umbrales['n_entidades']}", f"{umbrales['n_entidades']}", "entidades", "Cobertura geográfica"),
        ("poblacion_total_2020", f"{umbrales['poblacion_total']}", f"{umbrales['poblacion_total']}", "habitantes", "INEGI Censo 2020"),
        ("total_victimas_2025", f"{umbrales['victimas_total']}", f"{umbrales['victimas_total']}", "víctimas", "SESNSP IDVFC 2025"),
        ("total_homicidios_dolosos_2025", f"{umbrales['homicidios_total']}", f"{umbrales['homicidios_total']}", "víctimas", "SESNSP IDVFC 2025 (Homicidio doloso)"),
        ("total_unidades_gn_2025", f"{umbrales['unidades_total']}", f"{umbrales['unidades_total']}", "unidades", "INEGI CNSPF 2026 (cierre 2025)"),
        ("tasa_victimas_nacional_ponderada", f"{umbrales['tasa_victimas_nacional']:.2f}", f"{umbrales['tasa_victimas_nacional']:.6f}", "por 100k hab", "Umbral principal (total víctimas / población total * 100k)"),
        ("tasa_homicidios_nacional_ponderada", f"{umbrales['tasa_homicidios_nacional']:.2f}", f"{umbrales['tasa_homicidios_nacional']:.6f}", "por 100k hab", "Total homicidios dolosos / población total * 100k"),
        ("unidades_gn_nacional_ponderada", f"{umbrales['unidades_gn_nacional']:.2f}", f"{umbrales['unidades_gn_nacional']:.6f}", "por 100k hab", "Umbral principal (total unidades / población total * 100k)"),
        ("tasa_victimas_promedio_simple", f"{umbrales['tasa_victimas_simple']:.2f}", f"{umbrales['tasa_victimas_simple']:.6f}", "por 100k hab", "Sensibilidad (promedio simple de 32 tasas estatales; valor original del README)"),
        ("tasa_homicidios_promedio_simple", f"{umbrales['tasa_homicidios_simple']:.2f}", f"{umbrales['tasa_homicidios_simple']:.6f}", "por 100k hab", "Promedio simple de 32 tasas estatales"),
        ("unidades_gn_promedio_simple", f"{umbrales['unidades_gn_simple']:.2f}", f"{umbrales['unidades_gn_simple']:.6f}", "por 100k hab", "Sensibilidad (promedio simple de 32 densidades estatales; valor original del README)"),
        ("entidades_criterio_nacional_n", f"{len(lista_nacional)}", f"{len(lista_nacional)}", "entidades", "; ".join(r["entidad"] for r in lista_nacional)),
        ("entidades_criterio_simple_n", f"{len(lista_simple)}", f"{len(lista_simple)}", "entidades", "; ".join(r["entidad"] for r in lista_simple)),
        ("entidades_cambio_sensibilidad_n", f"{len(cambios)}", f"{len(cambios)}", "entidades", "; ".join(cambios)),
        ("spearman_victimas_vs_unidades_rho", f"{correlaciones['victimas_vs_unidades']['rho']:.4f}", f"{correlaciones['victimas_vs_unidades']['rho']:.6f}", "coeficiente rho", "tasa_victimas_100k vs unidades_gn_100k"),
        ("spearman_victimas_vs_unidades_p", f"{correlaciones['victimas_vs_unidades']['p_valor']:.4f}", f"{correlaciones['victimas_vs_unidades']['p_valor']:.6f}", "valor p", "tasa_victimas_100k vs unidades_gn_100k"),
        ("spearman_victimas_vs_unidades_n", f"{correlaciones['victimas_vs_unidades']['n']}", f"{correlaciones['victimas_vs_unidades']['n']}", "entidades", "Tamaño muestral"),
        ("spearman_homicidios_vs_unidades_rho", f"{correlaciones['homicidios_vs_unidades']['rho']:.4f}", f"{correlaciones['homicidios_vs_unidades']['rho']:.6f}", "coeficiente rho", "tasa_homicidios_100k vs unidades_gn_100k"),
        ("spearman_homicidios_vs_unidades_p", f"{correlaciones['homicidios_vs_unidades']['p_valor']:.4f}", f"{correlaciones['homicidios_vs_unidades']['p_valor']:.6f}", "valor p", "tasa_homicidios_100k vs unidades_gn_100k"),
        ("spearman_homicidios_vs_unidades_n", f"{correlaciones['homicidios_vs_unidades']['n']}", f"{correlaciones['homicidios_vs_unidades']['n']}", "entidades", "Tamaño muestral"),
    ]

    with open(ruta_salida, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["indicador", "valor_redondeado", "valor_exacto", "unidad", "detalle"])
        writer.writerows(registros)


def generar_grafica_dispersion(
    ruta_salida: Path,
    filas: list[dict],
    umbrales: dict[str, float],
    lista_nacional: list[dict],
    correlaciones: dict[str, dict[str, float | int]],
) -> None:
    """Genera la gráfica de dispersión de tasa de víctimas vs. unidades por 100k hab."""
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)

    u_nac = umbrales["unidades_gn_nacional"]
    v_nac = umbrales["tasa_victimas_nacional"]
    seleccionados = {r["entidad"] for r in lista_nacional}

    grupo_criterio = [r for r in filas if r["entidad"] in seleccionados]
    grupo_resto = [r for r in filas if r["entidad"] not in seleccionados]

    fig, ax = plt.subplots(figsize=(10.5, 6.8), dpi=200)
    fig.patch.set_facecolor("white")
    ax.set_facecolor("#fafafa")

    ax.fill_between([0, u_nac], v_nac, 585, color="#e8d6d6", alpha=0.4, zorder=0)

    ax.scatter(
        [r["unidades_gn_exacta"] for r in grupo_resto],
        [r["tasa_victimas_exacta"] for r in grupo_resto],
        color="#6c7a89",
        alpha=0.8,
        s=55,
        edgecolors="white",
        linewidth=0.7,
        label=f"Resto de entidades (n = {len(grupo_resto)})",
        zorder=3,
    )
    ax.scatter(
        [r["unidades_gn_exacta"] for r in grupo_criterio],
        [r["tasa_victimas_exacta"] for r in grupo_criterio],
        color="#b03a2e",
        alpha=0.95,
        s=75,
        edgecolors="white",
        linewidth=0.8,
        label=f"Tasa > {v_nac:.2f} y unidades < {u_nac:.2f} (n = {len(grupo_criterio)})",
        zorder=4,
    )

    ax.axhline(
        v_nac,
        color="#1f4e78",
        linestyle="-",
        linewidth=1.5,
        label=f"Umbral nacional víctimas: {v_nac:.2f} / 100k",
        zorder=2,
    )
    ax.axvline(
        u_nac,
        color="#2e7d32",
        linestyle="--",
        linewidth=1.5,
        label=f"Umbral nacional unidades GN: {u_nac:.2f} / 100k",
        zorder=2,
    )

    # Desplazamientos manuales en puntos para evitar superposiciones entre las 8 etiquetas
    offsets = {
        "Guanajuato": (14, 14),
        "México": (-12, 16),
        "Baja California": (18, 14),
        "Querétaro": (-20, 18),
        "Hidalgo": (-22, -2),
        "Morelos": (20, 10),
        "Aguascalientes": (-24, -26),
        "Tabasco": (10, -34),
    }

    for r in grupo_criterio:
        ent = r["entidad"]
        dx, dy = offsets.get(ent, (8, 6))
        ax.annotate(
            ent,
            xy=(r["unidades_gn_exacta"], r["tasa_victimas_exacta"]),
            xytext=(dx, dy),
            textcoords="offset points",
            fontsize=8.8,
            fontweight="bold",
            color="#2c2c2c",
            ha="left" if dx >= 0 else "right",
            arrowprops={
                "arrowstyle": "-",
                "color": "#777777",
                "lw": 0.75,
                "shrinkA": 2,
                "shrinkB": 4,
            },
            zorder=5,
        )

    rho = correlaciones["victimas_vs_unidades"]["rho"]
    pval = correlaciones["victimas_vs_unidades"]["p_valor"]

    ax.set_title(
        "Víctimas del fuero común vs. unidades de la Guardia Nacional por entidad (2025)\n"
        f"Análisis exploratorio (n = 32; Spearman rho = {rho:.4f}, p = {pval:.4f})",
        fontsize=12,
        fontweight="bold",
        pad=14,
        color="#1a1a1a",
    )
    ax.set_xlabel(
        "Unidades de infraestructura de la Guardia Nacional en funcionamiento (por 100 mil habitantes)",
        fontsize=10,
        labelpad=8,
    )
    ax.set_ylabel(
        "Víctimas del fuero común registradas (por 100 mil habitantes)",
        fontsize=10,
        labelpad=8,
    )
    ax.set_xlim(0.05, 2.20)
    ax.set_ylim(0, 575)
    ax.grid(True, linestyle=":", alpha=0.5, zorder=1)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#cccccc", fontsize=8.5)

    fig.text(
        0.01,
        0.015,
        "Fuente: Elaboración propia con datos del SESNSP (IDVFC_NM_dic25, 2025), "
        "INEGI (CNSPF 2026, cierre 2025) e INEGI (Censo de Población y Vivienda 2020).",
        fontsize=8,
        color="#555555",
    )

    fig.tight_layout(rect=[0, 0.04, 1, 1])
    fig.savefig(ruta_salida, dpi=200)
    plt.close(fig)


def verificar_consistencia_sql(
    db_path: Path,
    sql_path: Path,
    umbrales: dict[str, float],
    lista_nacional: list[dict],
    lista_simple: list[dict],
) -> None:
    """Verifica que las consultas SQL en sql/consultas.sql coincidan con Python."""
    sql_text = sql_path.read_text(encoding="utf-8")
    queries = [q.strip() for q in sql_text.split(";") if q.strip()]
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        q1 = dict(conn.execute(queries[0]).fetchone())
        q2 = [dict(r) for r in conn.execute(queries[1]).fetchall()]
        q3 = [dict(r) for r in conn.execute(queries[2]).fetchall()]

    assert q1["total_estados"] == umbrales["n_entidades"]
    assert q1["tasa_victimas_nacional_ponderada"] == round(umbrales["tasa_victimas_nacional"], 2)
    assert q1["unidades_gn_nacional_ponderada"] == round(umbrales["unidades_gn_nacional"], 2)
    assert q1["tasa_victimas_promedio_simple"] == round(umbrales["tasa_victimas_simple"], 2)
    assert q1["unidades_gn_promedio_simple"] == round(umbrales["unidades_gn_simple"], 2)

    def extraer_campos(filas: list[dict]) -> list[tuple]:
        return [
            (
                r["entidad"],
                r["tasa_victimas_100k"],
                r["tasa_homicidios_100k"],
                r["unidades_gn"],
                r["unidades_gn_100k"],
            )
            for r in filas
        ]

    assert extraer_campos(q2) == extraer_campos(lista_nacional), "Discrepancia SQL vs Python (nacional)"
    assert extraer_campos(q3) == extraer_campos(lista_simple), "Discrepancia SQL vs Python (simple)"


def main() -> None:
    filas = cargar_datos_estatales(CLEAN_CSV)
    umbrales = calcular_umbrales(filas)

    print("=== 1. COMPARACIÓN DE UMBRALES (NACIONAL PONDERADO vs. PROMEDIO SIMPLE) ===")
    print(f"Entidades analizadas (n): {umbrales['n_entidades']}")
    print(f"Población total (Censo 2020): {umbrales['poblacion_total']:,}")
    print(f"Víctimas del fuero común (2025): {umbrales['victimas_total']:,}")
    print(f"Homicidios dolosos (2025): {umbrales['homicidios_total']:,}")
    print(f"Unidades de infraestructura GN (cierre 2025): {umbrales['unidades_total']:,}\n")

    print("Tasa de víctimas por 100 mil habitantes:")
    print(f"  - Valor nacional ponderado (criterio principal): {umbrales['tasa_victimas_nacional']:.2f} ({umbrales['tasa_victimas_nacional']:.6f})")
    print(f"  - Promedio simple de 32 entidades (sensibilidad): {umbrales['tasa_victimas_simple']:.2f} ({umbrales['tasa_victimas_simple']:.6f})")
    print("  -> El valor original del README (282.82) correspondía al promedio simple.\n")

    print("Unidades de la GN por 100 mil habitantes:")
    print(f"  - Valor nacional ponderado (criterio principal): {umbrales['unidades_gn_nacional']:.2f} ({umbrales['unidades_gn_nacional']:.6f})")
    print(f"  - Promedio simple de 32 entidades (sensibilidad): {umbrales['unidades_gn_simple']:.2f} ({umbrales['unidades_gn_simple']:.6f})")
    print("  -> El valor original del README (0.89) correspondía al promedio simple.\n")

    lista_nacional = filtrar_entidades(
        filas, umbrales["tasa_victimas_nacional"], umbrales["unidades_gn_nacional"]
    )
    lista_simple = filtrar_entidades(
        filas, umbrales["tasa_victimas_simple"], umbrales["unidades_gn_simple"]
    )

    print("=== 2. ENTIDADES CON TASA > UMBRAL Y DENSIDAD < UMBRAL ===")
    print(f"Criterio principal — Valor nacional ponderado (> {umbrales['tasa_victimas_nacional']:.2f} y < {umbrales['unidades_gn_nacional']:.2f}): {len(lista_nacional)} entidades")
    for r in lista_nacional:
        print(f"  - {r['entidad']:20s} | Víctimas/100k: {r['tasa_victimas_100k']:6.2f} | Homicidios/100k: {r['tasa_homicidios_100k']:5.2f} | Unidades: {r['unidades_gn']:2d} | Unidades/100k: {r['unidades_gn_100k']:.2f}")

    print(f"\nAnálisis de sensibilidad — Promedio simple (> {umbrales['tasa_victimas_simple']:.2f} y < {umbrales['unidades_gn_simple']:.2f}): {len(lista_simple)} entidades")
    for r in lista_simple:
        print(f"  - {r['entidad']:20s} | Víctimas/100k: {r['tasa_victimas_100k']:6.2f} | Homicidios/100k: {r['tasa_homicidios_100k']:5.2f} | Unidades: {r['unidades_gn']:2d} | Unidades/100k: {r['unidades_gn_100k']:.2f}")

    nombres_nac = {r["entidad"] for r in lista_nacional}
    nombres_simp = {r["entidad"] for r in lista_simple}
    solo_simple = [r["entidad"] for r in lista_simple if r["entidad"] not in nombres_nac]
    solo_nacional = [r["entidad"] for r in lista_nacional if r["entidad"] not in nombres_simp]
    cambios = solo_simple + solo_nacional
    print("\nCambios entre criterios:")
    print(f"  - Entran solo con promedio simple (salen con nacional ponderado): {solo_simple}")
    print(f"  - Entran solo con nacional ponderado (salen con promedio simple): {solo_nacional}\n")

    correlaciones = calcular_spearman(filas)
    print("=== 3. CORRELACIÓN DE SPEARMAN (n = 32) ===")
    rv = correlaciones["victimas_vs_unidades"]
    rh = correlaciones["homicidios_vs_unidades"]
    print(f"  - Tasa de víctimas/100k vs. Unidades GN/100k:   rho = {rv['rho']:.4f} ({rv['rho']:.6f}), p = {rv['p_valor']:.4f} ({rv['p_valor']:.6f}), n = {rv['n']}")
    print(f"  - Tasa de homicidios/100k vs. Unidades GN/100k: rho = {rh['rho']:.4f} ({rh['rho']:.6f}), p = {rh['p_valor']:.4f} ({rh['p_valor']:.6f}), n = {rh['n']}\n")

    ruta_resumen = RESULTS_DIR / "resumen_resultados.csv"
    ruta_figura = FIGURES_DIR / "dispersion_victimas_vs_unidades.png"
    guardar_resumen_csv(ruta_resumen, umbrales, lista_nacional, lista_simple, cambios, correlaciones)
    generar_grafica_dispersion(ruta_figura, filas, umbrales, lista_nacional, correlaciones)
    verificar_consistencia_sql(DB_PATH, SQL_PATH, umbrales, lista_nacional, lista_simple)

    print("=== 4. VERIFICACIÓN SQL vs. PYTHON ===")
    print("SQL y Python coinciden exactamente en umbrales, tasas y listas de entidades.\n")
    print(f"Guardado resumen numérico: {ruta_resumen}")
    print(f"Guardada gráfica de dispersión: {ruta_figura}")


if __name__ == "__main__":
    main()
