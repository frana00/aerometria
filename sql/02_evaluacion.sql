-- El universo elegible se fija antes de consultar resultados futuros.
CREATE VIEW analisis.candidatas AS
WITH elegibles AS (
    SELECT a.anio+1 AS objetivo,a.ruta,a.pax,a.hhi,
           a.pax/b.pax-1 AS crecimiento_previo
    FROM analisis.ruta_anio a JOIN analisis.ruta_anio b
    ON a.ruta=b.ruta AND a.anio=b.anio+1
    WHERE a.ruta NOT LIKE '%612%' AND a.meses_positivos=12 AND b.meses_positivos=12
), posiciones AS (
    SELECT *,
        rank() OVER (PARTITION BY objetivo ORDER BY pax)
          +(count(*) OVER (PARTITION BY objetivo,pax)-1)/2 AS pos_pax,
        rank() OVER (PARTITION BY objetivo ORDER BY hhi)
          +(count(*) OVER (PARTITION BY objetivo,hhi)-1)/2 AS pos_hhi,
        count(*) OVER (PARTITION BY objetivo) AS n
    FROM elegibles
)
SELECT *, 100*pos_pax/n AS volumen, 50*(pos_pax+pos_hhi)/n AS mixto
FROM posiciones;

CREATE VIEW analisis.ranking AS
WITH scores AS (
    UNPIVOT analisis.candidatas ON volumen,mixto
    INTO NAME estrategia VALUE puntaje
)
SELECT *,row_number() OVER (
    PARTITION BY objetivo,estrategia ORDER BY puntaje DESC,ruta
) AS puesto FROM scores;

CREATE VIEW analisis.prueba_ranking AS
WITH nacional AS (
    SELECT anio,sum(pax) AS total FROM analisis.ruta_anio
    WHERE meses_periodo=12 GROUP BY anio
)
SELECT r.objetivo,r.estrategia,r.puesto,r.ruta,r.puntaje,
       a.meses_positivos, a.pax/r.pax-1 AS variacion,
       n.total/p.total-1 AS mercado, variacion>mercado AS supera
FROM analisis.ranking r JOIN nacional n ON n.anio=r.objetivo
JOIN nacional p ON p.anio=r.objetivo-1
JOIN analisis.ruta_anio a ON a.anio=r.objetivo AND a.ruta=r.ruta
WHERE r.puesto<=10;

-- Mantener todas las candidatas, incluso si dejan de informar tráfico.
CREATE VIEW analisis.pronostico AS
SELECT c.objetivo,c.ruta,t.mes,b.pax AS estimado,t.pax AS observado,t.estado,
       abs(t.pax-b.pax) AS error_absoluto
FROM analisis.candidatas c
JOIN analisis.ruta_mes t ON c.ruta=t.ruta AND c.objetivo=year(t.mes)
JOIN analisis.ruta_mes b ON b.ruta=t.ruta AND b.mes=t.mes-INTERVAL 1 YEAR;
