"""Genera únicamente recuentos mensuales para el notebook 03."""
import hashlib
from pathlib import Path
import duckdb

base = Path("datos/eda")
for linea in Path("operaciones.sha256").read_text().splitlines():
    firma, nombre = linea.split()
    digest = hashlib.sha256()
    with open(nombre, "rb") as f:
        for bloque in iter(lambda: f.read(1024**2), b""):
            digest.update(bloque)
    if digest.hexdigest() != firma:
        raise ValueError(f"Revisar el nuevo corte de {nombre}")

with duckdb.connect() as db:
    db.execute(Path("sql/operaciones/bitacora.sql").read_text())
    controles = [
        ("SELECT count(*) FROM aeropuertos", 8),
        ("SELECT count(DISTINCT oaci) FROM aeropuertos", 8),
        ("SELECT count(DISTINCT iata) FROM aeropuertos", 8),
        ("SELECT count(*) FROM aeropuertos WHERE zona_horaria='America/Santiago'", 8),
        ("SELECT count(*) FROM actividad", 1),
        ("SELECT count(*)-count(DISTINCT oaci) FROM operadores", 0),
        ("SELECT count(*)-count(DISTINCT (dt_operacion, origen,destino,aerolinea_dgac,numero_vuelo,matricula)) FROM seleccion", 0),
        ("SELECT count(DISTINCT ruta) FROM resumen", 7),
        ("SELECT sum(despegues)-(SELECT count(*) FROM seleccion) FROM resumen", 0),
    ]
    for consulta, esperado in controles:
        if db.execute(consulta).fetchone()[0] != esperado:
            raise ValueError(consulta)
    # Buscar también arribos y otras actividades, sin filtrar por ámbito.
    contraste = db.sql("""
        SELECT v.tipo_operacion, count(*) AS registros
        FROM 'fuentes/vuelos.parquet' v JOIN operadores g ON g.oaci=v.aerolinea_dgac
        WHERE g.grupo='SKY' AND year(dt_operacion AT TIME ZONE 'America/Santiago')=2025
          AND 'SCIE' IN (aeropuerto_oaci,aeropuerto_dgac_orig_dest)
          AND (aeropuerto_oaci IN ('SCFA','SCCF') OR aeropuerto_dgac_orig_dest IN ('SCFA','SCCF'))
        GROUP BY ALL
    """).fetchall()
    if contraste:
        raise ValueError(f"Revisar registros de SKY en el norte: {contraste}")
    archivo = base / "despegues.csv"
    db.sql("SELECT * FROM resumen ORDER BY ALL").write_csv(str(archivo), header=True)
    print(db.sql("SELECT grupo,sum(despegues) FROM resumen GROUP BY ALL ORDER BY 2 DESC").fetchall())
(base/"despegues.sha256").write_text(hashlib.sha256(archivo.read_bytes()).hexdigest()+"  despegues.csv\n")
