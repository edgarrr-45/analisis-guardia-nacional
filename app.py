"""Dashboard interactivo: Infraestructura de la Guardia Nacional e incidencia delictiva (2025)."""

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
from scipy.stats import spearmanr

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "clean" / "despliegue_vs_incidencia_2025.csv"

st.set_page_config(
    page_title="Guardia Nacional e Incidencia Delictiva 2025",
    page_icon="🛡️",
    layout="wide",
)


@st.cache_data
def cargar_datos() -> pd.DataFrame:
    df = pd.read_csv(DATA_PATH)
    df["tasa_victimas_exacta"] = df["total_victimas_2025"] / df["poblacion_2020"] * 100_000
    df["tasa_homicidios_exacta"] = df["homicidios_dolosos_2025"] / df["poblacion_2020"] * 100_000
    df["unidades_gn_exacta"] = df["unidades_gn"] / df["poblacion_2020"] * 100_000
    return df


def clasificar_cuadrante(row: pd.Series, umb_v: float, umb_u: float) -> str:
    alta_v = row["tasa_victimas_exacta"] > umb_v
    baja_u = row["unidades_gn_exacta"] < umb_u
    if alta_v and baja_u:
        return "1. Más delitos y menos unidades GN que el promedio"
    if alta_v and not baja_u:
        return "2. Más delitos y más unidades GN que el promedio"
    if not alta_v and baja_u:
        return "3. Menos delitos y menos unidades GN que el promedio"
    return "4. Menos delitos y más unidades GN que el promedio"


df = cargar_datos()

# --- Sidebar ---
st.sidebar.header("Filtros")
criterio = st.sidebar.radio(
    "¿Cómo calcular el promedio nacional?",
    ["Promedio nacional real (por población)", "Promedio simple de los 32 estados"],
    help=(
        "El promedio nacional real divide el total del país entre la población total. "
        "El promedio simple da el mismo peso a estados grandes y chicos."
    ),
)

pob_total = df["poblacion_2020"].sum()
vic_total = df["total_victimas_2025"].sum()
hom_total = df["homicidios_dolosos_2025"].sum()
uni_total = df["unidades_gn"].sum()

if criterio.startswith("Promedio nacional real"):
    umbral_v = vic_total / pob_total * 100_000
    umbral_u = uni_total / pob_total * 100_000
else:
    umbral_v = df["tasa_victimas_exacta"].mean()
    umbral_u = df["unidades_gn_exacta"].mean()

df["cuadrante"] = df.apply(clasificar_cuadrante, axis=1, args=(umbral_v, umbral_u))

cuadrantes_disponibles = [
    "1. Más delitos y menos unidades GN que el promedio",
    "2. Más delitos y más unidades GN que el promedio",
    "3. Menos delitos y menos unidades GN que el promedio",
    "4. Menos delitos y más unidades GN que el promedio",
]
cuadrantes_sel = st.sidebar.multiselect(
    "Ver grupos de estados:",
    options=cuadrantes_disponibles,
    default=cuadrantes_disponibles,
)

entidades_sel = st.sidebar.multiselect(
    "Buscar uno o más estados:",
    options=sorted(df["entidad"].tolist()),
    default=[],
)

df_filtrado = df[df["cuadrante"].isin(cuadrantes_sel)].copy()
if entidades_sel:
    df_filtrado = df_filtrado[df_filtrado["entidad"].isin(entidades_sel)]

# --- Header ---
st.title("Infraestructura de la Guardia Nacional e incidencia delictiva (2025)")
st.markdown(
    "Este tablero compara **cuántas instalaciones de la Guardia Nacional** hay en cada estado "
    "(compañías, cuarteles, estaciones, etc. al cierre de 2025) frente a **cuántas víctimas de delitos** "
    "se registraron en 2025, **ajustado por el tamaño de su población** (por cada 100 mil habitantes)."
)

# --- KPIs ---
c1, c2, c3, c4 = st.columns(4)
c1.metric(
    "Víctimas registradas (2025)",
    f"{vic_total:,}",
    f"Promedio: {umbral_v:.1f} por cada 100 mil hab.",
    help="Total de víctimas del fuero común reportadas por el SESNSP de enero a diciembre de 2025.",
)
c2.metric(
    "Unidades de la GN (cierre 2025)",
    f"{uni_total:,}",
    f"Promedio: {umbral_u:.2f} por cada 100 mil hab.",
    help="Instalaciones de la Guardia Nacional en funcionamiento según el Censo INEGI (CNSPF 2026).",
)
c3.metric(
    "Homicidios dolosos (2025)",
    f"{hom_total:,}",
    help="Subconjunto de víctimas correspondientes a homicidio doloso en 2025.",
)
criticas = df[df["cuadrante"] == "1. Más delitos y menos unidades GN que el promedio"]
c4.metric(
    "Estados con más delitos y menos GN",
    f"{len(criticas)} de 32",
    help="Estados que tienen más víctimas por habitante que el promedio y menos unidades GN por habitante.",
)

st.info(
    "**¿Cómo leer la gráfica?** Cada círculo es un estado (su tamaño representa su población). "
    "Las líneas punteadas marcan el promedio nacional. Los estados en **rojo** (arriba a la izquierda) "
    "son los que tienen **más víctimas por habitante** y **menos unidades de la GN por habitante** que el promedio."
)

# --- Gráfica interactiva ---
colores = {
    "1. Más delitos y menos unidades GN que el promedio": "#d62728",
    "2. Más delitos y más unidades GN que el promedio": "#ff7f0e",
    "3. Menos delitos y menos unidades GN que el promedio": "#1f77b4",
    "4. Menos delitos y más unidades GN que el promedio": "#2ca02c",
}

fig = px.scatter(
    df_filtrado,
    x="unidades_gn_100k",
    y="tasa_victimas_100k",
    color="cuadrante",
    color_discrete_map=colores,
    size="poblacion_2020",
    size_max=35,
    hover_name="entidad",
    hover_data={
        "cuadrante": False,
        "unidades_gn_100k": ":.2f",
        "tasa_victimas_100k": ":.2f",
        "tasa_homicidios_100k": ":.2f",
        "unidades_gn": True,
        "total_victimas_2025": ":,",
        "poblacion_2020": ":,",
    },
    labels={
        "unidades_gn_100k": "Unidades GN por cada 100 mil habitantes → (más a la derecha = mayor presencia)",
        "tasa_victimas_100k": "Víctimas por cada 100 mil habitantes → (más arriba = más delitos)",
        "cuadrante": "Situación del estado",
        "unidades_gn": "Total de unidades GN",
        "tasa_homicidios_100k": "Homicidios dolosos / 100k hab.",
        "total_victimas_2025": "Total de víctimas (2025)",
        "poblacion_2020": "Población (Censo 2020)",
    },
    title="Comparación por estado: Víctimas de delitos vs. Unidades de la Guardia Nacional (2025)",
)

fig.add_vline(
    x=umbral_u,
    line_dash="dash",
    line_color="gray",
    annotation_text=f"Promedio GN ({umbral_u:.2f})",
    annotation_position="top right",
)
fig.add_hline(
    y=umbral_v,
    line_dash="dash",
    line_color="gray",
    annotation_text=f"Promedio víctimas ({umbral_v:.1f})",
    annotation_position="bottom right",
)
fig.update_layout(height=560, legend_title_text="")
st.plotly_chart(fig, use_container_width=True)

# --- Tabla y descarga ---
st.subheader(f"Tabla de estados ({len(df_filtrado)} mostrados)")
tabla_mostrar = df_filtrado[
    [
        "entidad",
        "cuadrante",
        "tasa_victimas_100k",
        "tasa_homicidios_100k",
        "unidades_gn",
        "unidades_gn_100k",
        "victimas_por_unidad_gn",
        "total_victimas_2025",
    ]
].sort_values("tasa_victimas_100k", ascending=False).rename(
    columns={
        "entidad": "Estado",
        "cuadrante": "Situación",
        "tasa_victimas_100k": "Víctimas / 100k hab.",
        "tasa_homicidios_100k": "Homicidios / 100k hab.",
        "unidades_gn": "Unidades GN",
        "unidades_gn_100k": "Unidades GN / 100k hab.",
        "victimas_por_unidad_gn": "Víctimas por unidad GN",
        "total_victimas_2025": "Total víctimas (2025)",
    }
)

st.dataframe(tabla_mostrar, use_container_width=True, hide_index=True)

csv_bytes = tabla_mostrar.to_csv(index=False).encode("utf-8")
st.download_button(
    "Descargar esta tabla en Excel/CSV",
    data=csv_bytes,
    file_name="guardia_nacional_estados_2025.csv",
    mime="text/csv",
)

# --- Nota técnica ---
with st.expander("Nota técnica y fuentes de datos"):
    sp_vic = spearmanr(df["tasa_victimas_exacta"], df["unidades_gn_exacta"])
    sp_hom = spearmanr(df["tasa_homicidios_exacta"], df["unidades_gn_exacta"])
    st.markdown(
        f"""
        - **Fuentes:** Víctimas del fuero común 2025 (SESNSP), Unidades de infraestructura de la Guardia Nacional en funcionamiento al cierre de 2025 (INEGI, CNSPF 2026) y Población estatal (INEGI, Censo 2020).
        - **Alcance:** Este tablero es únicamente descriptivo; no mide desempeño operativo ni incluye personal desplegado (dato reservado por confidencialidad en el censo).
        - **Correlación estadística (Spearman, n = 32):** No se observa una relación estadística significativa entre tener más unidades por habitante y tener más o menos delitos (`rho = {sp_vic.statistic:.4f}`, `p = {sp_vic.pvalue:.4f}` para víctimas; `rho = {sp_hom.statistic:.4f}`, `p = {sp_hom.pvalue:.4f}` para homicidios).
        """
    )
