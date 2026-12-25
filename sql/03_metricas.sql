CREATE VIEW analisis.resumen_ranking AS
SELECT objetivo,estrategia,count(*) AS seleccionadas,count(supera) AS evaluables,
       countif(supera) AS aciertos,countif(variacion>0) AS crecen,
       countif(meses_positivos<12) AS discontinuas,
       countif(supera AND meses_positivos=12) AS aciertos_continuas,
       max(mercado) AS crecimiento_nacional
FROM analisis.prueba_ranking GROUP BY ALL;

CREATE VIEW analisis.resumen_pronostico AS
WITH detalle AS (
    SELECT *,bool_and(estado='positivo') OVER (PARTITION BY objetivo,ruta) AS continua
    FROM analisis.pronostico
)
SELECT objetivo,count(DISTINCT mes) AS meses,count(DISTINCT ruta) AS candidatas,
       count(DISTINCT ruta) FILTER (continua) AS continuas,
       countif(observado IS NULL) AS ausentes,countif(observado=0) AS ceros,
       sum(error_absoluto)/nullif(sum(observado),0) AS wape_observado,
       sum(error_absoluto) FILTER (continua)/nullif(sum(observado) FILTER (continua),0) AS wape_continuas,
       avg(error_absoluto) AS mae_observado
FROM detalle GROUP BY ALL;
