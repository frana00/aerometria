-- Flujo independiente del modelo de tráfico. Ejecutar con preparar_operaciones.py.
CREATE VIEW aeropuertos AS
SELECT oaci,iata,zona_horaria FROM 'fuentes/dim.aeropuerto.csv'
WHERE iata IN ('CCP','PMC','CJC','ANF','IQQ','LSC','SCL','ARI');

CREATE VIEW actividad AS
SELECT codigo FROM 'fuentes/dim.actividad_dgac.csv'
WHERE codigo='U' AND descripcion LIKE 'Pasajeros%';

CREATE VIEW operadores AS
SELECT oaci, upper(grupo_desc) AS grupo FROM 'fuentes/dim.aerolinea.csv'
WHERE NOT es_carga AND vigente_hasta IS NULL
  AND upper(grupo_desc) IN ('LATAM','JETSMART','SKY','DAP');

CREATE TEMP TABLE seleccion AS
SELECT dt_operacion, dt_operacion AT TIME ZONE 'America/Santiago' AS hora_local,
       a.iata AS origen, b.iata AS destino, aerolinea_dgac, numero_vuelo, matricula,
       coalesce(g.grupo,'OTROS') AS grupo,coalesce(modelo_avion,'ND') AS modelo
FROM 'fuentes/vuelos.parquet' v
JOIN aeropuertos a ON v.aeropuerto_oaci=a.oaci
JOIN aeropuertos b ON v.aeropuerto_dgac_orig_dest=b.oaci
JOIN actividad u ON v.actividad_cod=u.codigo
LEFT JOIN operadores g ON v.aerolinea_dgac=g.oaci
WHERE tipo_operacion='D' AND NOT es_internacional
  AND 'CCP' IN (a.iata,b.iata) AND a.iata<>b.iata
  AND hora_local >= TIMESTAMP '2023-01-01' AND hora_local < TIMESTAMP '2026-01-01';

CREATE VIEW resumen AS
SELECT date_trunc('month',hora_local)::DATE AS mes,
       least(origen,destino)||'-'||greatest(origen,destino) AS ruta,
       grupo, IF(grupo='OTROS','OTROS',modelo) AS aeronave, count(*) AS despegues
FROM seleccion GROUP BY ALL;
