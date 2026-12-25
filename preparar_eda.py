"""Congela los tres agregados de tráfico para el EDA de noviembre de 2026."""
from pathlib import Path
import hashlib
import shutil
import csv
import duckdb

raiz = Path(__file__).resolve().parent
origen = raiz / 'salida'
destino = raiz / 'datos' / 'eda'
destino.mkdir(parents=True, exist_ok=True)
archivos = {'cuotas.csv': 'anio,ruta,grupo,pax,cuota', 'ruta_mes.csv': 'ruta,mes,pax,estado'}
esperadas = set((raiz / 'fuentes.sha256').read_text().splitlines())
if not set((origen / 'insumos.sha256').read_text().splitlines()) <= esperadas:
    raise ValueError('Corte diferente. Revisar fuentes y conclusiones antes de sustituir los datos.')
for nombre, cabecera in archivos.items():
    with (origen / nombre).open(encoding='utf-8') as f:
        if next(csv.reader(f)) != cabecera.split(','):
            raise ValueError(f'Columnas inesperadas en {nombre}')
for nombre in archivos:
    shutil.copyfile(origen / nombre, destino / nombre)
(destino / 'datos.sha256').write_text(''.join(
    f'{hashlib.sha256((destino / n).read_bytes()).hexdigest()}  {n}\n' for n in archivos))

# La cuota anual no permite distinguir un mes aislado de un año de actividad.

with duckdb.connect(str(origen / 'aerometria.duckdb'), read_only=True) as con:
    mensual = con.sql("""
        SELECT mes, ruta, grupo, sum(pax)::BIGINT AS pax
        FROM modelo.f_trafico JOIN modelo.dim_tramo USING(tramo)
        GROUP BY ALL ORDER BY mes, ruta, grupo
    """)
    mensual.write_csv(str(destino / 'grupo_mes.csv'), header=True)
(destino / 'grupo_mes.sha256').write_text(
    hashlib.sha256((destino / 'grupo_mes.csv').read_bytes()).hexdigest() + '  grupo_mes.csv\n')
