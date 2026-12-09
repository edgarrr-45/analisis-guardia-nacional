-- Consultas SQL: Infraestructura de la Guardia Nacional e incidencia delictiva por entidad (2025)
-- Base de datos: data/clean/guardia_nacional.db
-- Tabla: despliegue_estatal_2025

-- 1. Panorama nacional: totales, valores nacionales ponderados (criterio principal)
--    y promedios simples estatales (análisis de sensibilidad)
SELECT
    COUNT(*) AS total_estados,
    SUM(poblacion_2020) AS poblacion_total_2020,
    SUM(total_victimas_2025) AS total_victimas_nacional,
    SUM(homicidios_dolosos_2025) AS total_homicidios_nacional,
    SUM(unidades_gn) AS total_unidades_gn,
    ROUND(SUM(total_victimas_2025) * 100000.0 / SUM(poblacion_2020), 2) AS tasa_victimas_nacional_ponderada,
    ROUND(SUM(homicidios_dolosos_2025) * 100000.0 / SUM(poblacion_2020), 2) AS tasa_homicidios_nacional_ponderada,
    ROUND(SUM(unidades_gn) * 100000.0 / SUM(poblacion_2020), 2) AS unidades_gn_nacional_ponderada,
    ROUND(AVG(CAST(total_victimas_2025 AS REAL) * 100000.0 / poblacion_2020), 2) AS tasa_victimas_promedio_simple,
    ROUND(AVG(CAST(unidades_gn AS REAL) * 100000.0 / poblacion_2020), 2) AS unidades_gn_promedio_simple
FROM despliegue_estatal_2025;

-- 2. Criterio principal (valor nacional ponderado):
--    Entidades con tasa de víctimas superior y densidad de unidades inferior al valor nacional
WITH umbrales AS (
    SELECT
        SUM(total_victimas_2025) * 100000.0 / SUM(poblacion_2020) AS tv_nacional,
        SUM(unidades_gn) * 100000.0 / SUM(poblacion_2020) AS tu_nacional
    FROM despliegue_estatal_2025
)
SELECT
    d.entidad,
    d.tasa_victimas_100k,
    d.tasa_homicidios_100k,
    d.unidades_gn,
    d.unidades_gn_100k,
    d.victimas_por_unidad_gn
FROM despliegue_estatal_2025 AS d
CROSS JOIN umbrales AS u
WHERE (CAST(d.total_victimas_2025 AS REAL) * 100000.0 / d.poblacion_2020) > u.tv_nacional
  AND (CAST(d.unidades_gn AS REAL) * 100000.0 / d.poblacion_2020) < u.tu_nacional
ORDER BY (CAST(d.total_victimas_2025 AS REAL) * 100000.0 / d.poblacion_2020) DESC;

-- 3. Análisis de sensibilidad (promedio simple de las 32 entidades):
--    Entidades con tasa de víctimas superior y densidad de unidades inferior al promedio simple
WITH umbrales_simples AS (
    SELECT
        AVG(CAST(total_victimas_2025 AS REAL) * 100000.0 / poblacion_2020) AS tv_simple,
        AVG(CAST(unidades_gn AS REAL) * 100000.0 / poblacion_2020) AS tu_simple
    FROM despliegue_estatal_2025
)
SELECT
    d.entidad,
    d.tasa_victimas_100k,
    d.tasa_homicidios_100k,
    d.unidades_gn,
    d.unidades_gn_100k,
    d.victimas_por_unidad_gn
FROM despliegue_estatal_2025 AS d
CROSS JOIN umbrales_simples AS u
WHERE (CAST(d.total_victimas_2025 AS REAL) * 100000.0 / d.poblacion_2020) > u.tv_simple
  AND (CAST(d.unidades_gn AS REAL) * 100000.0 / d.poblacion_2020) < u.tu_simple
ORDER BY (CAST(d.total_victimas_2025 AS REAL) * 100000.0 / d.poblacion_2020) DESC;

-- 4. Clasificación descriptiva por cuadrantes respecto al valor nacional ponderado
WITH umbrales AS (
    SELECT
        SUM(total_victimas_2025) * 100000.0 / SUM(poblacion_2020) AS tv_nacional,
        SUM(unidades_gn) * 100000.0 / SUM(poblacion_2020) AS tu_nacional
    FROM despliegue_estatal_2025
)
SELECT
    d.entidad,
    d.tasa_victimas_100k,
    d.unidades_gn_100k,
    CASE
        WHEN (CAST(d.total_victimas_2025 AS REAL) * 100000.0 / d.poblacion_2020) > u.tv_nacional
         AND (CAST(d.unidades_gn AS REAL) * 100000.0 / d.poblacion_2020) < u.tu_nacional
            THEN 'Tasa superior al valor nacional / Densidad inferior al valor nacional'
        WHEN (CAST(d.total_victimas_2025 AS REAL) * 100000.0 / d.poblacion_2020) > u.tv_nacional
            THEN 'Tasa superior al valor nacional / Densidad superior o igual al valor nacional'
        WHEN (CAST(d.unidades_gn AS REAL) * 100000.0 / d.poblacion_2020) < u.tu_nacional
            THEN 'Tasa inferior o igual al valor nacional / Densidad inferior al valor nacional'
        ELSE 'Tasa inferior o igual al valor nacional / Densidad superior o igual al valor nacional'
    END AS cuadrante_descriptivo
FROM despliegue_estatal_2025 AS d
CROSS JOIN umbrales AS u
ORDER BY (CAST(d.total_victimas_2025 AS REAL) * 100000.0 / d.poblacion_2020) DESC;

-- 5. Top 5 entidades con mayor razón de víctimas registradas por unidad de infraestructura
SELECT
    entidad,
    total_victimas_2025,
    unidades_gn,
    victimas_por_unidad_gn
FROM despliegue_estatal_2025
ORDER BY victimas_por_unidad_gn DESC
LIMIT 5;
