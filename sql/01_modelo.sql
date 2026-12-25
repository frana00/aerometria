-- El año de corte entre archivos es explícito. La zona de preparación
-- conserva los códigos originales para poder investigar discrepancias.
CREATE SCHEMA prep;
CREATE SCHEMA modelo;
CREATE SCHEMA analisis;
CREATE TABLE prep.jac AS
SELECT make_date("Año"::INTEGER, Mes::INTEGER, 1) AS mes,
       trim(Grupo) AS grupo, trim(Cod_Operador) AS operador,
       trim(ORIG_1_N) AS localidad_o, trim(DEST_1_N) AS localidad_d,
       trim(ORIG_1) AS origen, trim(DEST_1) AS destino,
       PASAJEROS::BIGINT AS pax, filename LIKE '%historico.csv' AS historico
FROM read_csv(['fuentes/trafico_historico.csv','fuentes/trafico.csv'],
              delim=';', all_varchar=true, filename=true)
WHERE NAC='NACIONAL' AND "Año"::INTEGER >= 2017;

CREATE VIEW prep.diferencias AS
WITH c AS (
    SELECT mes,grupo,origen,destino,historico,sum(pax) AS pax
    FROM prep.jac WHERE year(mes) BETWEEN 2022 AND 2025 GROUP BY ALL
)
SELECT mes,grupo,origen,destino FROM c
GROUP BY ALL HAVING count(*)<>2 OR min(pax)<>max(pax);

-- Equivalencias analíticas por localidad, no certifican identidad de pistas.
CREATE TABLE prep.equivalencias(antiguo VARCHAR PRIMARY KEY, actual VARCHAR, localidad VARCHAR);
INSERT INTO prep.equivalencias VALUES
    ('700','CPP','PICA'),('600','TNM','ANTÁRTICA CHILENA'),('601','DPB','BAHIA INUTIL');

CREATE TABLE prep.unificada AS
SELECT j.* EXCLUDE(origen,destino),j.origen AS origen_jac,j.destino AS destino_jac,
       coalesce(o.actual,j.origen) AS origen,coalesce(d.actual,j.destino) AS destino
FROM prep.jac j
LEFT JOIN prep.equivalencias o ON j.origen=o.antiguo AND j.localidad_o=o.localidad AND year(j.mes)<2022
LEFT JOIN prep.equivalencias d ON j.destino=d.antiguo AND j.localidad_d=d.localidad AND year(j.mes)<2022
WHERE historico = (year(mes)<2022);

CREATE TABLE modelo.dim_mes AS
SELECT fecha::DATE AS mes, year(fecha) AS anio, month(fecha) AS numero
FROM generate_series(DATE '2017-01-01',
    (SELECT max(mes) FROM prep.unificada), INTERVAL 1 MONTH) AS t(fecha);
ALTER TABLE modelo.dim_mes ADD PRIMARY KEY(mes);

CREATE TABLE modelo.dim_grupo AS SELECT DISTINCT grupo FROM prep.unificada;
ALTER TABLE modelo.dim_grupo ADD PRIMARY KEY(grupo);

CREATE TABLE modelo.dim_tramo AS
SELECT DISTINCT origen || '>' || destino AS tramo, origen,destino,
       least(origen,destino)||'-'||greatest(origen,destino) AS ruta,
       'SCL' IN (origen,destino) AS incluye_scl
FROM prep.unificada;
ALTER TABLE modelo.dim_tramo ADD PRIMARY KEY(tramo);

CREATE TABLE modelo.f_trafico (
    mes DATE REFERENCES modelo.dim_mes(mes),
    grupo VARCHAR REFERENCES modelo.dim_grupo(grupo),
    tramo VARCHAR REFERENCES modelo.dim_tramo(tramo),
    pax BIGINT NOT NULL CHECK (pax>=0),
    PRIMARY KEY(mes,grupo,tramo)
);
INSERT INTO modelo.f_trafico
SELECT mes,grupo,origen||'>'||destino,sum(pax)
FROM prep.unificada GROUP BY ALL;

CREATE VIEW analisis.ruta_mes AS
WITH observado AS (
    SELECT ruta,mes,sum(pax) AS pax
    FROM modelo.f_trafico JOIN modelo.dim_tramo USING(tramo) GROUP BY ALL
)
SELECT ruta,mes,pax,
       CASE WHEN pax IS NULL THEN 'sin registro'
            WHEN pax=0 THEN 'cero informado' ELSE 'positivo' END AS estado
FROM (SELECT DISTINCT ruta FROM modelo.dim_tramo)
CROSS JOIN modelo.dim_mes LEFT JOIN observado USING(ruta,mes);

-- Recalcular las cuotas sobre el año, nunca sumar índices mensuales.
CREATE VIEW analisis.cuotas AS
WITH totales AS (
    SELECT year(mes) AS anio,ruta,grupo,sum(pax) AS pax
    FROM modelo.f_trafico JOIN modelo.dim_tramo USING(tramo)
    GROUP BY ALL HAVING sum(pax)>0
)
SELECT *, pax / sum(pax) OVER (PARTITION BY anio,ruta) AS cuota FROM totales;

CREATE VIEW analisis.ruta_anio AS
WITH competencia AS (
    SELECT anio,ruta,count(*) AS grupos,sum(cuota*cuota) AS hhi
    FROM analisis.cuotas GROUP BY ALL
)
SELECT year(mes) AS anio,r.ruta,sum(pax) AS pax,count(*) AS meses_periodo,
       count(pax) AS meses_informados,count(*) FILTER (pax>0) AS meses_positivos,
       grupos,hhi
FROM analisis.ruta_mes r LEFT JOIN competencia c
ON year(r.mes)=c.anio AND r.ruta=c.ruta
GROUP BY ALL;
