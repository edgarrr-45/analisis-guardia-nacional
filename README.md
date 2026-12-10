# Infraestructura de la Guardia Nacional e incidencia delictiva por entidad (2025)

Ejercicio descriptivo y exploratorio con datos públicos para examinar la relación entre la infraestructura territorial de la **Guardia Nacional (GN)** y las víctimas registradas del fuero común por entidad federativa en México durante **2025**. Este trabajo no evalúa desempeño operativo ni formula recomendaciones de asignación de recursos.

**Tablero interactivo:** [gn-incidencia-2025.streamlit.app](https://gn-incidencia-2025.streamlit.app/)

[![Abrir en Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://gn-incidencia-2025.streamlit.app/)

---

## Resumen

Se cruzaron las cifras estatales de **2025** de víctimas registradas del fuero común (**362,281** víctimas totales, incluidos **23,374** homicidios dolosos) con las unidades de infraestructura de la Guardia Nacional en funcionamiento al cierre de **2025** (**880** unidades) y la población estatal del Censo **2020** (**126,014,024** habitantes) en las **32** entidades federativas (`n = 32`).

Tomando como referencia principal los **valores nacionales ponderados** por población (**287.49** víctimas por cada 100 mil habitantes y **0.70** unidades de la GN por cada 100 mil habitantes), **8 entidades** registraron simultáneamente una tasa de víctimas superior al valor nacional y una densidad de unidades inferior al valor nacional (en el análisis de sensibilidad con promedios simples estatales —**282.82** y **0.89** por 100 mil— resultan **10 entidades**, al incorporarse Chihuahua y Sinaloa). La correlación de rangos de Spearman entre densidad de unidades y tasa de víctimas fue débil y no significativa (`rho = -0.1393`, `p = 0.4470`, `n = 32`).

Los resultados se pueden explorar en el [tablero interactivo](https://gn-incidencia-2025.streamlit.app/), que permite cambiar el criterio del umbral y filtrar por grupo o entidad.

*(Todos los valores agregados provienen de [`results/resumen_resultados.csv`](results/resumen_resultados.csv)).*

---

## Fuentes de datos

1. **Víctimas del fuero común (2025)**
   - **Institución:** Secretariado Ejecutivo del Sistema Nacional de Seguridad Pública (SESNSP).
   - **Año de referencia:** 2025 (suma de enero a diciembre de 2025 para los 13 tipos de delito incluidos en el catálogo de víctimas del fuero común).
   - **Archivo:** `data/raw/IDVFC_NM_dic25.csv`
   - **Enlace:** [Datos abiertos de incidencia delictiva — SESNSP](https://www.gob.mx/sesnsp/acciones-y-programas/datos-abiertos-de-incidencia-delictiva)

2. **Infraestructura de la Guardia Nacional (cierre de 2025)**
   - **Institución:** Instituto Nacional de Estadística y Geografía (INEGI) — *Censo Nacional de Seguridad Pública Federal (CNSPF) 2026*.
   - **Año de referencia:** Al cierre de 2025 (verificado en `metadatos_cnspf_2026.txt`, campo `Temporal: 2025-01-01-2025-12-31`, y en `0_indice_cnspf2026.csv`: *"al cierre del año 2025"*).
   - **Archivo:** `data/raw/infraestructura/conjunto_de_datos/m1s1p1cp1_cnspf2026.csv` (880 unidades en funcionamiento; según `m1s1p1_cnspf2026.csv`, comprenden 389 compañías, 291 estaciones y subestaciones, 73 campos militares, 47 otras unidades similares, 32 coordinaciones estatales, 32 coordinaciones de batallón de seguridad en carreteras e instalaciones, 15 cuarteles y 1 centro de mando).
   - **Nota sobre personal:** En `data/raw/recursos_humanos/conjunto_de_datos/m1s2p16_cnspf2026.csv`, las cifras estatales de coordinaciones regionales y personal desplegado aparecen clasificadas como `NP` (*No publicable por el principio de confidencialidad o por reserva de información*).
   - **Enlace:** [Censo Nacional de Seguridad Pública Federal 2026 — INEGI](https://www.inegi.org.mx/programas/cnspf/2026/)

3. **Población estatal (2020)**
   - **Institución:** INEGI — *Censo de Población y Vivienda 2020*.
   - **Año de referencia:** 2020.
   - **Archivo:** [`data/reference/poblacion_inegi_2020.csv`](data/reference/poblacion_inegi_2020.csv) (32 entidades; total nacional: `126,014,024` habitantes). Este archivo de referencia **viene incluido en el repositorio** para facilitar la reproducción sin necesidad de descargarlo por separado.
   - **Enlace:** [Censo de Población y Vivienda 2020 — INEGI](https://www.inegi.org.mx/programas/ccpv/2020/)

---

## Metodología

- **Cálculo de tasas por 100 mil habitantes:** Para cada entidad $i \in \{1,\dots,32\}$ se calculó:
  $$\text{Tasa por 100k}_i = \frac{\text{Conteo}_i}{\text{Población 2020}_i} \times 100\,000$$
  aplicado a víctimas del fuero común, homicidios dolosos y unidades de infraestructura de la GN en funcionamiento.
- **Definición de umbrales:**
  - **Criterio principal (valor nacional ponderado):** Razón entre el total nacional de cada variable y la población nacional total por $100\,000$:
    - Víctimas del fuero común: $362\,281 / 126\,014\,024 \times 100\,000 = \mathbf{287.49}$ por 100 mil habitantes (`287.492605`).
    - Unidades de la GN: $880 / 126\,014\,024 \times 100\,000 = \mathbf{0.70}$ por 100 mil habitantes (`0.698335`).
  - **Análisis de sensibilidad (promedio simple estatal):** Media aritmética simple de las 32 tasas estatales:
    - Víctimas del fuero común: **282.82** por 100 mil habitantes (`282.820440`).
    - Unidades de la GN: **0.89** por 100 mil habitantes (`0.892360`).
- **Prueba estadística:** Se aplicó la correlación de rangos de **Spearman** (`scipy.stats.spearmanr`, $n = 32$) sobre las tasas exactas sin redondeo previo (para evitar empates artificiales por redondeo) entre la densidad de unidades de la GN y: (1) la tasa de víctimas del fuero común, y (2) la tasa de homicidios dolosos.
- **Consistencia Python–SQL:** Las consultas en [`sql/consultas.sql`](sql/consultas.sql) replican exactamente los mismos umbrales ponderados y promedios simples sobre la base SQLite regenerada en `data/clean/guardia_nacional.db`.

---

## Hallazgos

### Entidades con tasa de víctimas superior y densidad de unidades inferior al valor nacional

Bajo el criterio principal (tasa de víctimas $> 287.49$ y densidad de unidades $< 0.70$ por 100 mil habitantes), **8 entidades** cumplen ambas condiciones:

| Entidad | Víctimas / 100k hab | Homicidios dolosos / 100k hab | Unidades GN | Unidades GN / 100k hab |
| :--- | :---: | :---: | :---: | :---: |
| **Guanajuato** | 491.95 | 41.17 | 37 | 0.60 |
| **México** | 475.57 | 8.94 | 58 | 0.34 |
| **Baja California** | 429.42 | 45.48 | 26 | 0.69 |
| **Querétaro** | 401.82 | 6.54 | 13 | 0.55 |
| **Hidalgo** | 390.94 | 9.41 | 15 | 0.49 |
| **Morelos** | 377.17 | 56.76 | 12 | 0.61 |
| **Aguascalientes** | 372.75 | 7.08 | 8 | 0.56 |
| **Tabasco** | 359.28 | 28.51 | 15 | 0.62 |

> **Nota sobre Baja California:** Baja California (`0.69` unidades/100k redondeado; `0.6898` exacto) cumple el criterio por un margen muy estrecho frente al valor nacional ponderado (`0.70` redondeado; `0.6983` exacto), ubicándose apenas `0.0085` unidades por cada 100 mil habitantes por debajo del umbral.

### Correlación de rangos de Spearman (`n = 32`)

| Par de variables | $\rho$ (Spearman) | Valor $p$ | $n$ |
| :--- | :---: | :---: | :---: |
| Tasa de víctimas / 100k vs. Unidades GN / 100k | `-0.1393` | `0.4470` | 32 |
| Tasa de homicidios dolosos / 100k vs. Unidades GN / 100k | `0.1910` | `0.2951` | 32 |

**Interpretación:** En ambos pares se observa una correlación monótona débil y estadísticamente no significativa ($p = 0.4470$ y $p = 0.2951$), lo que indica que en este corte transversal estatal no se observa una asociación monótona consistente entre mayor densidad de infraestructura de la GN y menor o mayor incidencia registrada.

### Gráfica de dispersión

![Víctimas del fuero común vs. unidades de la Guardia Nacional por entidad (2025)](figures/dispersion_victimas_vs_unidades.png)

### Análisis de sensibilidad con el promedio simple estatal

Cuando se sustituyen los umbrales nacionales ponderados (`287.49` y `0.70`) por los promedios simples de las 32 tasas estatales (`282.82` y `0.89`), el subconjunto aumenta de **8 a 10 entidades**. Las **2 entidades que cambian** al pasar de un criterio a otro son **Chihuahua** y **Sinaloa**, que cumplen el umbral bajo el promedio simple pero quedan fuera con el valor nacional ponderado debido a que su densidad de unidades (`0.86` y `0.76` por 100 mil, respectivamente) supera el valor nacional ponderado (`0.70`):

| Entidad | Víctimas / 100k hab | Homicidios dolosos / 100k hab | Unidades GN | Unidades GN / 100k hab | Condición en valor nacional (`> 287.49`, `< 0.70`) | Condición en promedio simple (`> 282.82`, `< 0.89`) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Guanajuato** | 491.95 | 41.17 | 37 | 0.60 | Cumple | Cumple |
| **México** | 475.57 | 8.94 | 58 | 0.34 | Cumple | Cumple |
| **Baja California** | 429.42 | 45.48 | 26 | 0.69 | Cumple | Cumple |
| **Querétaro** | 401.82 | 6.54 | 13 | 0.55 | Cumple | Cumple |
| **Chihuahua** | 398.60 | 47.86 | 32 | 0.86 | No cumple (`0.86 >= 0.70`) | **Cumple (cambio)** |
| **Hidalgo** | 390.94 | 9.41 | 15 | 0.49 | Cumple | Cumple |
| **Morelos** | 377.17 | 56.76 | 12 | 0.61 | Cumple | Cumple |
| **Aguascalientes** | 372.75 | 7.08 | 8 | 0.56 | Cumple | Cumple |
| **Sinaloa** | 360.56 | 54.94 | 23 | 0.76 | No cumple (`0.76 >= 0.70`) | **Cumple (cambio)** |
| **Tabasco** | 359.28 | 28.51 | 15 | 0.62 | Cumple | Cumple |

---

## Tablero interactivo

El proyecto incluye un tablero en Streamlit publicado en [gn-incidencia-2025.streamlit.app](https://gn-incidencia-2025.streamlit.app/). Permite:

- Cambiar el criterio del umbral entre el valor nacional ponderado (criterio principal) y el promedio simple de los 32 estados (análisis de sensibilidad).
- Filtrar las entidades por grupo (A a D) o buscarlas por nombre.
- Ver la gráfica de dispersión con tooltip por entidad, y descargar la tabla en CSV.

Usa los mismos datos de `data/clean/despliegue_vs_incidencia_2025.csv` y `results/resumen_resultados.csv`, por lo que sus cifras coinciden con las de este README.

> La aplicación está alojada en el plan gratuito de Streamlit Community Cloud. Si lleva días sin visitas, puede mostrar un botón para reactivarla y tardar unos segundos en cargar.

**Ejecutarlo localmente** (después de seguir los pasos de "Cómo reproducir"):

```bash
.venv/bin/pip install -r requirements.txt
.venv/bin/streamlit run app.py
```

En Windows (PowerShell):

```powershell
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\streamlit run app.py
```

---

## Limitaciones

- **Infraestructura no equivale a personal ni capacidad operativa:** Contabilizar inmuebles (cuarteles, compañías, estaciones, entre otros) no mide el número de elementos desplegados, el equipamiento ni la cobertura territorial real; además, el dato de personal desplegado por entidad en el CNSPF 2026 aparece reservado (`NP`).
- **Ausencia de superficie territorial y geografía:** Entidades con extensiones territoriales y topografías muy distintas reciben el mismo indicador si tienen igual número de unidades por habitante, al no incorporarse la superficie estatal (km²) ni la red carretera.
- **Sesgo de denuncia y ámbito de competencia:** Las cifras de víctimas del fuero común dependen de las carpetas de investigación registradas ante fiscalías estatales y excluyen la cifra negra no denunciada. Además, gran parte de los delitos del fuero común corresponde principalmente al ámbito de las policías estatales y municipales.
- **Causalidad inversa y ausencia de inferencia causal:** Una mayor o menor presencia de infraestructura en entidades con alta incidencia no permite concluir si el despliegue reduce o no el delito, pues los despliegues pueden concentrarse precisamente en las entidades donde previamente existe mayor incidencia delictiva.
- **Desfase demográfico:** Se utilizó la población del Censo 2020 como denominador para tasas de 2025, lo cual puede distorsionar ligeramente las tasas en entidades con crecimiento poblacional distinto al nacional entre 2020 y 2025.
- **Sesgo por tamaño de población:** al haber unidades mínimas por entidad (32 coordinaciones estatales y 32 coordinaciones de batallón, una por estado), las entidades con menor población tienen mayor densidad por habitante por construcción.
- **Tamaño muestral y carácter exploratorio:** El análisis trabaja con datos agregados estatales ($n = 32$), lo que otorga bajo poder estadístico y puede ocultar heterogeneidad municipal o regional al interior de cada entidad.

---

## Siguientes pasos posibles

Como ampliaciones estrictamente analíticas (sin implicar recomendaciones operativas):

1. Incorporar la **superficie territorial** estatal (unidades por cada $1\,000\text{ km}^2$) y la densidad de vías federales como variables descriptivas adicionales.
2. Analizar por separado delitos de alto impacto con menor subregistro (como el **homicidio doloso**) frente al resto de los delitos del fuero común.
3. Integrar los datos de **personal desplegado por entidad** en caso de que el INEGI o la institución publiquen versiones desagregadas en ediciones futuras.
4. Construir una **serie multianual** (comparando ediciones anteriores y posteriores del CNSPF y del SESNSP) para observar cambios temporales en infraestructura e incidencia.

---

## Cómo reproducir

1. **Descargar los datos crudos** desde los enlaces indicados en la sección **Fuentes de datos** y colocarlos en `data/raw/` (carpeta excluida del repositorio en `.gitignore`) con estos nombres exactos:
   - `data/raw/IDVFC_NM_dic25.csv`
   - `data/raw/infraestructura/conjunto_de_datos/m1s1p1cp1_cnspf2026.csv`

   *(El archivo [`data/reference/poblacion_inegi_2020.csv`](data/reference/poblacion_inegi_2020.csv) ya viene incluido en el repositorio).*

2. **Ejecutar el flujo completo** desde la raíz del repositorio:

**Linux / macOS:**
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/limpieza_y_cruce.py
.venv/bin/python scripts/analisis_exploratorio.py
```

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python scripts\limpieza_y_cruce.py
.\.venv\Scripts\python scripts\analisis_exploratorio.py
```

3. **Ejecutar manualmente las consultas SQL** de [`sql/consultas.sql`](sql/consultas.sql) sobre la base SQLite generada (usando el módulo `sqlite3` incluido en Python):

**Linux / macOS:**
```bash
.venv/bin/python -c "
import sqlite3
sql = open('sql/consultas.sql', encoding='utf-8').read()
with sqlite3.connect('data/clean/guardia_nacional.db') as conn:
    for i, q in enumerate([s.strip() for s in sql.split(';') if s.strip()], 1):
        print(f'=== Consulta {i} ===')
        for row in conn.execute(q).fetchall():
            print(row)
"
```

**Windows (PowerShell):**
```powershell
.\.venv\Scripts\python -c "import sqlite3; sql = open('sql/consultas.sql', encoding='utf-8').read(); conn = sqlite3.connect('data/clean/guardia_nacional.db'); [print(f'=== Consulta {i} ===\n' + '\n'.join(map(str, conn.execute(q).fetchall()))) for i, q in enumerate([s.strip() for s in sql.split(';') if s.strip()], 1)]"
```

---

## Licencia y atribución

- **Código fuente:** El código de análisis y procesamiento en este repositorio se distribuye bajo la **Licencia MIT** ([`LICENSE`](LICENSE)).
- **Datos públicos:** Los conjuntos de datos originales pertenecen a sus respectivas instituciones y se utilizan con fines descriptivos y de análisis:
  - **SESNSP:** *Víctimas del fuero común* (`IDVFC_NM_dic25.csv`, 2025).
  - **INEGI:** *Censo Nacional de Seguridad Pública Federal (CNSPF) 2026* (`m1s1p1cp1_cnspf2026.csv`, cierre 2025).
  - **INEGI:** *Censo de Población y Vivienda 2020* (`poblacion_inegi_2020.csv`).
