"""Tablero interactivo: Infraestructura de la Guardia Nacional e incidencia delictiva por entidad (2025)."""

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

BASE_DIR = Path(__file__).parent
DATA_PATH = BASE_DIR / "data" / "clean" / "despliegue_vs_incidencia_2025.csv"
RESUMEN_PATH = BASE_DIR / "results" / "resumen_resultados.csv"
ESCALA_TASA = 100_000

GRUPOS_ORDEN = [
    "A: Más víctimas, menos unidades",
    "B: Más víctimas, más unidades",
    "C: Menos víctimas, menos unidades",
    "D: Menos víctimas, más unidades",
]

PALETA_GRUPOS = {
    "A: Más víctimas, menos unidades": "#0072B2",
    "B: Más víctimas, más unidades": "#E69F00",
    "C: Menos víctimas, menos unidades": "#7570B3",
    "D: Menos víctimas, más unidades": "#6C757D",
}

SIMBOLOS_GRUPOS = {
    "A: Más víctimas, menos unidades": "diamond",
    "B: Más víctimas, más unidades": "square",
    "C: Menos víctimas, menos unidades": "circle",
    "D: Menos víctimas, más unidades": "triangle-up",
}

# Desplazamientos en píxeles (ax, ay) para anotaciones con flecha del grupo A
DESPLAZAMIENTO_ETIQUETAS = {
    "Guanajuato": (44, -26),
    "México": (-20, -36),
    "Baja California": (48, -36),
    "Querétaro": (-64, -14),
    "Chihuahua": (54, -26),
    "Hidalgo": (-48, 12),
    "Morelos": (140, -2),
    "Aguascalientes": (-48, 34),
    "Sinaloa": (56, 16),
    "Tabasco": (18, 28),
}

st.set_page_config(
    page_title="Guardia Nacional e incidencia delictiva (2025)",
    page_icon="📊",
    layout="wide",
)

# Evita truncamiento en tarjetas KPI y oculta etiquetas de entidades en pantallas angostas
st.markdown(
    """
    <style>
    [data-testid="stMetricLabel"] p {
        white-space: normal;
        overflow-wrap: break-word;
    }
    @media (max-width: 767px) {
        .js-plotly-plot .annotation:not([data-index="0"]):not([data-index="1"]) {
            display: none !important;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def cargar_datos_estatales(ruta: Path) -> pd.DataFrame:
    df = pd.read_csv(ruta)
    df["tasa_victimas_exacta"] = df["total_victimas_2025"] / df["poblacion_2020"] * ESCALA_TASA
    df["tasa_homicidios_exacta"] = df["homicidios_dolosos_2025"] / df["poblacion_2020"] * ESCALA_TASA
    df["unidades_gn_exacta"] = df["unidades_gn"] / df["poblacion_2020"] * ESCALA_TASA
    df["victimas_por_unidad_exacta"] = df["total_victimas_2025"] / df["unidades_gn"]
    return df


@st.cache_data
def cargar_resumen(ruta: Path) -> dict[str, dict[str, float]]:
    resumen_df = pd.read_csv(ruta)
    resultado: dict[str, dict[str, float]] = {}
    for _, row in resumen_df.iterrows():
        valor_exacto = pd.to_numeric(row["valor_exacto"], errors="coerce")
        valor_red = pd.to_numeric(row["valor_redondeado"], errors="coerce")
        resultado[str(row["indicador"])] = {
            "exacto": float(valor_exacto) if pd.notna(valor_exacto) else 0.0,
            "redondeado": float(valor_red) if pd.notna(valor_red) else 0.0,
        }
    return resultado


def clasificar_grupo(row: pd.Series, umb_v: float, umb_u: float) -> str:
    alta_v = row["tasa_victimas_exacta"] > umb_v
    baja_u = row["unidades_gn_exacta"] < umb_u
    if alta_v and baja_u:
        return GRUPOS_ORDEN[0]
    if alta_v and not baja_u:
        return GRUPOS_ORDEN[1]
    if not alta_v and baja_u:
        return GRUPOS_ORDEN[2]
    return GRUPOS_ORDEN[3]


df = cargar_datos_estatales(DATA_PATH)
resumen = cargar_resumen(RESUMEN_PATH)

n_entidades = len(df)
pob_total = int(df["poblacion_2020"].sum())
vic_total = int(df["total_victimas_2025"].sum())
hom_total = int(df["homicidios_dolosos_2025"].sum())
uni_total = int(df["unidades_gn"].sum())

umb_v_nac = vic_total / pob_total * ESCALA_TASA
umb_h_nac = hom_total / pob_total * ESCALA_TASA
umb_u_nac = uni_total / pob_total * ESCALA_TASA

umb_v_simple = float(df["tasa_victimas_exacta"].mean())
umb_h_simple = float(df["tasa_homicidios_exacta"].mean())
umb_u_simple = float(df["unidades_gn_exacta"].mean())

rho_vic = resumen["spearman_victimas_vs_unidades_rho"]["exacto"]
p_vic = resumen["spearman_victimas_vs_unidades_p"]["exacto"]
n_spearman_vic = int(resumen["spearman_victimas_vs_unidades_n"]["exacto"])
rho_hom = resumen["spearman_homicidios_vs_unidades_rho"]["exacto"]
p_hom = resumen["spearman_homicidios_vs_unidades_p"]["exacto"]

grupos_nac = df.apply(clasificar_grupo, axis=1, args=(umb_v_nac, umb_u_nac))
grupos_sim = df.apply(clasificar_grupo, axis=1, args=(umb_v_simple, umb_u_simple))

set_nac = set(df.loc[grupos_nac == GRUPOS_ORDEN[0], "entidad"])
set_sim = set(df.loc[grupos_sim == GRUPOS_ORDEN[0], "entidad"])
entidades_cambio = sorted(set_nac.symmetric_difference(set_sim))

# --- Barra lateral ---
st.sidebar.header("Configuración")
opciones_criterio = [
    "Valor nacional ponderado por población",
    f"Promedio simple de los {n_entidades} estados (análisis de sensibilidad)",
]
criterio = st.sidebar.radio(
    "¿Cómo calcular el umbral?",
    opciones_criterio,
    index=0,
)
st.sidebar.caption(
    "**Valor nacional ponderado:** divide el total nacional entre la población total del país "
    "(criterio principal). **Promedio simple:** media aritmética de las tasas estatales, "
    "dando el mismo peso a entidades grandes y pequeñas."
)

es_ponderado = criterio == opciones_criterio[0]
if es_ponderado:
    umbral_v, umbral_h, umbral_u = umb_v_nac, umb_h_nac, umb_u_nac
    etiqueta_umbral = "Valor nacional"
else:
    umbral_v, umbral_h, umbral_u = umb_v_simple, umb_h_simple, umb_u_simple
    etiqueta_umbral = "Promedio simple"

df["grupo"] = df.apply(clasificar_grupo, axis=1, args=(umbral_v, umbral_u))

st.sidebar.markdown("**Filtrar por grupo:**")
grupos_sel = [
    grupo
    for idx, grupo in enumerate(GRUPOS_ORDEN)
    if st.sidebar.checkbox(grupo, value=True, key=f"grupo_chk_{idx}")
]
st.sidebar.caption("La comparación en cada grupo es contra el umbral elegido.")

entidades_sel = st.sidebar.multiselect(
    "Filtrar por entidad (opcional):",
    options=sorted(df["entidad"].tolist()),
    default=[],
    placeholder="Elige uno o más estados",
)

df_filtrado = df[df["grupo"].isin(grupos_sel)].copy()
if entidades_sel:
    df_filtrado = df_filtrado[df_filtrado["entidad"].isin(entidades_sel)]

cumplen_activo = df[df["grupo"] == GRUPOS_ORDEN[0]]

# --- Encabezado y resumen ---
st.title("Infraestructura de la Guardia Nacional e incidencia delictiva por entidad (2025)")
st.markdown(
    "Análisis descriptivo con datos públicos. No evalúa desempeño operativo ni formula recomendaciones. "
    "La infraestructura (inmuebles) no equivale a personal ni a capacidad operativa."
)
st.markdown(
    f"Con el criterio seleccionado (**{criterio}**), **{len(cumplen_activo)} de {n_entidades} entidades** "
    f"presentan una tasa de víctimas superior al umbral ({umbral_v:.2f}) y una densidad de unidades inferior "
    f"al umbral ({umbral_u:.2f}) por cada 100 mil habitantes.  \n"
    f"La correlación de rangos de Spearman entre densidad de unidades y tasa de víctimas es débil y no "
    f"significativa (`rho = {rho_vic:.4f}`, `p = {p_vic:.4f}`, `n = {n_spearman_vic}`)."
)

if entidades_cambio:
    lista_cambio = ", ".join(entidades_cambio)
    st.caption(
        f"Nota de sensibilidad: con el otro criterio, {len(entidades_cambio)} entidades cambian de grupo: {lista_cambio}."
    )

# --- Tarjetas KPI ---
k1, k2, k3, k4 = st.columns(4)
with k1:
    st.metric("Víctimas registradas", f"{vic_total:,}")
    st.caption(f"{etiqueta_umbral}: {umbral_v:.2f} por 100 mil hab.")
with k2:
    st.metric("Unidades de la GN", f"{uni_total:,}")
    st.caption(f"{etiqueta_umbral}: {umbral_u:.2f} por 100 mil hab.")
with k3:
    st.metric("Homicidios dolosos", f"{hom_total:,}")
    st.caption(f"{etiqueta_umbral}: {umbral_h:.2f} por 100 mil hab.")
with k4:
    st.metric("Cumplen la condición", f"{len(cumplen_activo)} de {n_entidades}")
    st.caption(GRUPOS_ORDEN[0])

st.divider()

# --- Gráfica de dispersión ---
st.subheader("Víctimas del fuero común vs. densidad de unidades de la Guardia Nacional (2025)")
mostrar_nombres_a = st.checkbox("Mostrar nombres (solo grupo A)", value=True)

fig = px.scatter(
    df_filtrado,
    x="unidades_gn_exacta",
    y="tasa_victimas_exacta",
    color="grupo",
    symbol="grupo",
    color_discrete_map=PALETA_GRUPOS,
    symbol_map=SIMBOLOS_GRUPOS,
    category_orders={"grupo": GRUPOS_ORDEN},
    size="poblacion_2020",
    size_max=32,
    custom_data=[
        "entidad",
        "grupo",
        "tasa_victimas_exacta",
        "unidades_gn_exacta",
        "poblacion_2020",
        "unidades_gn",
        "total_victimas_2025",
    ],
    labels={
        "unidades_gn_exacta": "Unidades de la GN por 100 mil habitantes",
        "tasa_victimas_exacta": "Víctimas por 100 mil habitantes",
        "grupo": "",
    },
)

fig.update_traces(
    hovertemplate=(
        "<b>%{customdata[0]}</b><br>"
        "Grupo: %{customdata[1]}<br>"
        "Víctimas / 100 mil hab.: %{customdata[2]:.2f}<br>"
        "Unidades GN / 100 mil hab.: %{customdata[3]:.2f}<br>"
        "Población (Censo 2020): %{customdata[4]:,}<br>"
        "Unidades totales GN: %{customdata[5]:,}<br>"
        "Víctimas totales (2025): %{customdata[6]:,}"
        "<extra></extra>"
    ),
    marker={"line": {"width": 1, "color": "#FFFFFF"}},
)

# Líneas de umbral primero (índices 0 y 1 de annotations para mantenerlas visibles en móvil)
fig.add_vline(
    x=umbral_u,
    line_dash="dash",
    line_color="#495057",
    annotation_text=f"{etiqueta_umbral}: {umbral_u:.2f}",
    annotation_position="top right",
)
fig.add_hline(
    y=umbral_v,
    line_dash="dash",
    line_color="#495057",
    annotation_text=f"{etiqueta_umbral}: {umbral_v:.2f}",
    annotation_position="bottom right",
)

# Anotaciones con flecha solo para el grupo A (se ocultan en pantallas < 768 px vía CSS)
if mostrar_nombres_a:
    df_grupo_a = df_filtrado[df_filtrado["grupo"] == GRUPOS_ORDEN[0]]
    for _, row in df_grupo_a.iterrows():
        entidad = str(row["entidad"])
        ax, ay = DESPLAZAMIENTO_ETIQUETAS.get(entidad, (30, -25))
        fig.add_annotation(
            x=float(row["unidades_gn_exacta"]),
            y=float(row["tasa_victimas_exacta"]),
            text=entidad,
            showarrow=True,
            arrowhead=2,
            arrowsize=1,
            arrowwidth=1.1,
            arrowcolor="#0072B2",
            ax=ax,
            ay=ay,
            font={"size": 11, "color": "#1A1D23"},
            bgcolor="rgba(255, 255, 255, 0.88)",
            bordercolor="rgba(0, 114, 178, 0.35)",
            borderwidth=1,
            borderpad=2,
        )

fig.update_layout(
    height=530,
    xaxis={"range": [-0.12, max(float(df["unidades_gn_exacta"].max()) * 1.1, 1.0)]},
    yaxis={"range": [0, float(df["tasa_victimas_exacta"].max()) * 1.12]},
    legend={
        "orientation": "h",
        "yanchor": "top",
        "y": -0.22,
        "xanchor": "left",
        "x": 0.0,
        "title_text": "",
        "font": {"size": 11},
    },
    margin={"t": 25, "b": 140, "l": 55, "r": 15},
)
st.plotly_chart(fig, width="stretch", config={"displaylogo": False})
st.caption(
    "El color y el símbolo distinguen cada grupo respecto al umbral elegido. "
    "El tamaño de cada burbuja representa la población estatal (Censo 2020). "
    "En pantallas angostas las etiquetas de texto se ocultan para evitar traslapes y quedan disponibles en el tooltip."
)

# --- Tabla ---
st.subheader(f"Detalle por entidad ({len(df_filtrado)} de {n_entidades})")

tabla = (
    df_filtrado[
        [
            "entidad",
            "grupo",
            "tasa_victimas_exacta",
            "tasa_homicidios_exacta",
            "unidades_gn",
            "unidades_gn_exacta",
            "victimas_por_unidad_exacta",
            "total_victimas_2025",
            "poblacion_2020",
        ]
    ]
    .sort_values("tasa_victimas_exacta", ascending=False)
    .rename(
        columns={
            "entidad": "Entidad",
            "grupo": "Grupo",
            "tasa_victimas_exacta": "Víctimas / 100k hab.",
            "tasa_homicidios_exacta": "Homicidios dolosos / 100k hab.",
            "unidades_gn": "Unidades GN",
            "unidades_gn_exacta": "Unidades GN / 100k hab.",
            "victimas_por_unidad_exacta": "Víctimas por unidad GN",
            "total_victimas_2025": "Total víctimas",
            "poblacion_2020": "Población (Censo 2020)",
        }
    )
)

st.dataframe(
    tabla,
    width="stretch",
    hide_index=True,
    column_config={
        "Víctimas / 100k hab.": st.column_config.NumberColumn(format="%.2f"),
        "Homicidios dolosos / 100k hab.": st.column_config.NumberColumn(format="%.2f"),
        "Unidades GN": st.column_config.NumberColumn(format="%d"),
        "Unidades GN / 100k hab.": st.column_config.NumberColumn(format="%.2f"),
        "Víctimas por unidad GN": st.column_config.NumberColumn(format="%.2f"),
        "Total víctimas": st.column_config.NumberColumn(format="%,d"),
        "Población (Censo 2020)": st.column_config.NumberColumn(format="%,d"),
    },
)

tabla_csv = tabla.copy()
for col in [
    "Víctimas / 100k hab.",
    "Homicidios dolosos / 100k hab.",
    "Unidades GN / 100k hab.",
    "Víctimas por unidad GN",
]:
    tabla_csv[col] = tabla_csv[col].map(lambda x: f"{x:.2f}")

st.download_button(
    "Descargar tabla (CSV)",
    data=tabla_csv.to_csv(index=False).encode("utf-8-sig"),
    file_name="guardia_nacional_incidencia_2025.csv",
    mime="text/csv",
)

# --- Limitaciones (abierta) ---
bc_densidad = float(df.loc[df["entidad"] == "Baja California", "unidades_gn_exacta"].iloc[0])

st.subheader("Limitaciones")
st.markdown(
    f"""
- Infraestructura no equivale a personal ni a capacidad operativa; el dato de personal por entidad no es público.
- Hay unidades mínimas por entidad ({n_entidades} coordinaciones estatales y {n_entidades} de batallón, una por estado), por lo que los estados con menos población tienen mayor densidad por habitante por construcción.
- Las víctimas del fuero común dependen de denuncias y de las fiscalías; gran parte de este delito es competencia de policías estatales y municipales.
- Que haya más infraestructura donde hay más víctimas no permite concluir que funcione o no: puede haber causalidad inversa.
- Se usa la población del Censo 2020 como denominador de datos 2025.
- n = {n_entidades}, análisis exploratorio. Baja California cumple el criterio principal por un margen muy estrecho ({bc_densidad:.4f} contra {umb_u_nac:.4f}).
"""
)

# --- Fuentes y notas técnicas (cerrado) ---
with st.expander("Fuentes y notas técnicas", expanded=False):
    st.markdown(
        f"""
- **Víctimas del fuero común (2025):** Secretariado Ejecutivo del Sistema Nacional de Seguridad Pública (SESNSP), cifras de enero a diciembre de 2025.
- **Infraestructura de la Guardia Nacional (cierre de 2025):** Instituto Nacional de Estadística y Geografía (INEGI), *Censo Nacional de Seguridad Pública Federal (CNSPF) 2026* (unidades en funcionamiento al cierre de 2025).
- **Población estatal (2020):** INEGI, *Censo de Población y Vivienda 2020*.
- **Correlación de Spearman (`n = {n_spearman_vic}`):**
  - Víctimas / 100 mil hab. vs. Unidades GN / 100 mil hab.: `rho = {rho_vic:.4f}`, `p = {p_vic:.4f}`.
  - Homicidios dolosos / 100 mil hab. vs. Unidades GN / 100 mil hab.: `rho = {rho_hom:.4f}`, `p = {p_hom:.4f}`.
- **Cálculo:** Las clasificaciones y correlaciones usan las tasas exactas sin redondeo previo.
"""
    )

# --- Pie de página ---
st.divider()
st.caption(
    "Repositorio: https://github.com/edgarrr-45/analisis-guardia-nacional  |  "
    "Autor: Edgar Gaytan. Datos públicos de SESNSP e INEGI."
)
