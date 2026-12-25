"""Ejecutar desde Aerometria con python3 construir.py."""
from pathlib import Path
import hashlib
import tempfile
import duckdb


def comprobar(con, nombre, consulta, esperado):
    valor = con.execute(consulta).fetchone()[0]
    if valor != esperado:
        raise ValueError(f"{nombre}: se obtuvo {valor}, se esperaba {esperado}")
    print("OK", nombre)


def validar(con):
    controles = [
        ("Pica antes y después del cambio", """select count(*) from analisis.ruta_mes
         where ruta='CPP-SCL' and year(mes) in (2021,2022) and pax>0""", 24),
        ("Claves antiguas normalizadas", """select count(*) from prep.unificada
         where origen in ('600','601','700') or destino in ('600','601','700')""", 0),
        ("Separación de ceros y ausencias", """select count(distinct estado)
         from analisis.ruta_mes""", 3),
        ("Solapamiento doméstico", "select count(*) from prep.diferencias", 0),
        ("Integridad de registros", """select count(*) from prep.unificada
         where pax is null or pax<0 or origen=destino or grupo='' or origen='' or destino=''""", 0),
        ("Calendario sin huecos nacionales", """select count(*) from modelo.dim_mes
         anti join prep.unificada using(mes)""", 0),
        ("Conciliación mensual", """with a as (select mes,sum(pax) p from prep.unificada group by mes),
         b as (select mes,sum(pax) p from analisis.ruta_mes group by mes)
         select count(*) from a full join b using(mes) where a.p is distinct from b.p""", 0),
        ("Cuotas y HHI", """select count(*) from (select anio,ruta from analisis.cuotas
         group by all having abs(sum(cuota)-1)>1e-9 or sum(cuota*cuota) not between 0 and 1)""", 0),
        ("Pares únicos por período", """select count(*)-count(distinct (mes,ruta))
         from analisis.ruta_mes""", 0),
        ("Historial del pronóstico", "select count(*) from analisis.pronostico where estimado is null or estimado<=0", 0),
        ("Pasajeros nacionales 2025", "select sum(pax) from analisis.ruta_anio where anio=2025", 16108293),
        ("Rutas con tráfico 2025", "select count(*) from analisis.ruta_anio where anio=2025 and pax>0", 59),
        ("Rutas continuas 2025", "select count(*) from analisis.ruta_anio where anio=2025 and meses_positivos=12", 36),
        ("Ambos sentidos Calama", "select pax from analisis.ruta_anio where anio=2025 and ruta='CJC-SCL'", 2284480),
        ("Piloto de ranking", """select list(aciertos order by objetivo,estrategia)
         from analisis.resumen_ranking where objetivo in (2024,2025)""", [5,3,3,2]),
        ("Piloto estacional", """select list(round(wape_continuas*100,2) order by objetivo)
         from analisis.resumen_pronostico where objetivo in (2024,2025)""", [12.99,10.67])
    ]
    for control in controles:
        comprobar(con, *control)


def construir():
    salida = Path("salida")
    salida.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=salida) as carpeta:
        temp = Path(carpeta)
        with duckdb.connect(str(temp / "aerometria.duckdb")) as con:
            for archivo in sorted(Path("sql").glob("*.sql")):
                con.execute(archivo.read_text(encoding="utf-8"))
            validar(con)
            for tabla in ("modelo.dim_mes", "modelo.dim_tramo", "modelo.dim_grupo",
                          "modelo.f_trafico", "analisis.ruta_mes", "analisis.ruta_anio",
                          "analisis.cuotas", "analisis.ranking", "analisis.prueba_ranking",
                          "analisis.resumen_ranking", "analisis.pronostico", "analisis.resumen_pronostico"):
                archivo = temp / (tabla.split(".")[1] + ".csv")
                con.execute(f"COPY (SELECT * FROM {tabla} ORDER BY ALL) TO '{archivo}' (HEADER)")
        fuentes = [Path("fuentes") / nombre for nombre in ("trafico_historico.csv", "trafico.csv")]
        (temp/"insumos.sha256").write_text("".join(
            f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f}\n" for f in fuentes))
        for archivo in temp.iterdir():
            archivo.replace(salida / archivo.name)


if __name__ == "__main__":
    construir()
