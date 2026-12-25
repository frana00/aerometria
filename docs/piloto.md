# Auditoría piloto · archivo histórico

Los objetivos y horizontes de este documento corresponden a la exploración inicial. La [evaluación semestral](../notebooks/06_backtesting.ipynb) utiliza cinco rutas por estrategia. Ejecuta los comandos desde la raíz del repositorio.

## Auditoría exploratoria original

Estos resultados documentan el piloto anterior a la normalización de códigos. Para el análisis actual usar la guía y los resultados de `construir.py`.

Corte del 25 de diciembre de 2026. Estudio exploratorio local de rutas nacionales. La pregunta inicial es si la concentración del mercado ayuda a identificar rutas que superarán el crecimiento del tráfico nacional durante el año siguiente.

## Qué se puede construir

| Componente | Evidencia y alcance |
|---|---|
| Mercado, cuotas y mapa | [Tráfico de la JAC](https://datos.gob.cl/dataset/trafico-aereo). 251.117 filas históricas y 26.371 del archivo mensual. Hay códigos, nombres y distancia. Para el mapa falta validar coordenadas y equivalencias históricas. |
| Competencia | HHI por ruta como suma de cuotas de grupos al cuadrado. En Santiago–Calama, DAP aportó 8 de 2.284.480 pasajeros en 2025. Contar grupos por igual exageraría su presencia. |
| Frecuencias | [Bitácora](https://datos.gob.cl/dataset/operaciones-aeronaves) con 5.369.935 registros de despegue de enero de 2000 a noviembre de 2026, de distintas actividades. Filtrar operaciones de pasajeros, homologar códigos y convertir UTC antes de cruzar por mes. No sumar llegadas y salidas del mismo vuelo. |
| Ocupación | ASK y RPK de enero de 2002 a noviembre de 2026 por aerolínea y ámbito nacional o internacional. No hay desglose por ruta en este archivo. |
| Simulador | Recalcular rankings con distintos pesos y mostrar sensibilidad. Un escenario no representa ingresos esperados. |
| Rutas sin servicio | No hay demanda observada de quienes viajarían con un servicio nuevo. Los tramos no permiten identificar todos los viajes con conexión. Dejar como investigación aparte. |

## Controles

Se compararon 8.165 combinaciones de año, mes, grupo y tramo nacional en 2022–2025. Coinciden los pasajeros de pago en todas. Se conserva el histórico hasta 2021 y la serie mensual desde 2022. Sin nulos en las claves revisadas. Se agrupan ambos sentidos ordenando códigos de origen y destino. Se usa PASAJEROS según los [ejemplos JAC](https://jac-mtt.github.io/jac-docs/docs/ejemplo-reuso-datos/reuso-trafico/), sin sumar PAX_LIB. La suma nacional e internacional de diciembre de 2025 coincide con los 2.545.841 del [informe oficial](https://www.jac.gob.cl/wp-content/uploads/2026/01/202512-Informe.pdf).

En 2025 hubo 16.108.293 pasajeros de pago nacionales. De 59 pares con tráfico positivo, 38 no incluyen Santiago y 36 presentan tráfico en los 12 meses. Entre estas últimas, 10 tuvieron un solo grupo durante el año. Analizar por separado las rutas estacionales y las de servicio especial. No interpretar una ausencia de registros como cero sin comprobar la causa.

## Pruebas piloto

Se exigen 24 meses anteriores consecutivos con pasajeros positivos. Se comparan las diez primeras rutas por volumen previo con las diez primeras por suma de rangos percentiles de volumen y HHI del año previo, con igual peso. Un acierto significa superar la variación nacional anual, incluso cuando esta es negativa. Se suman los pasajeros observados del año de prueba, incluidos años con interrupciones. Ninguna seleccionada carecía de registros todo el año.

| Año | Candidatas | Variación nacional | Solo volumen | Volumen y HHI |
|---|---:|---:|---:|---:|
| 2024 | 35 | +7,65 % | 3/10 | 5/10 |
| 2025 | 37 | −1,48 % | 2/10 | 3/10 |

Dos cortes con series revisadas no prueban superioridad. Para una evaluación operativa hay que considerar el retraso de publicación, fijar reglas antes de evaluar nuevos períodos y distinguir entre crecer y caer menos. Un HHI alto también puede reflejar barreras de entrada. El ejercicio no mide el efecto de incorporar una aerolínea.

Para pronosticar se repitió el mismo mes del año anterior. WAPE es la suma de errores absolutos por ruta y mes dividida por los pasajeros observados. Solo se evaluaron rutas con todos los meses de prueba positivos. Esto excluye interrupciones y favorece a las rutas de mayor volumen.

| Prueba | Evaluables / candidatas | WAPE |
|---|---:|---:|
| 2024 | 34/35 | 12,99 % |
| 2025 | 35/37 | 10,67 % |
| Enero–noviembre de 2026 | 34/36 | 7,80 % |

Antes de elegir modelo, medir también el error por ruta y evaluar por separado las interrupciones. Los datos de 2026 ya se exploraron y no constituyen una prueba final intacta.

## Fuentes complementarias

Se revisó el [boletín EMAT de octubre de 2026](https://www.ine.gob.cl/docs/default-source/actividad-del-turismo/boletines/2026/maqueta_emat_dataoctubre2026.pdf?sfvrsn=3a0e73a8_4) con pernoctaciones regionales. Falta homologar la serie histórica y sus revisiones. El [Censo 2024](https://redatam.ine.gob.cl/) permite explorar población comunal. Definir áreas de influencia sin atribuir todo el tráfico de una región a un aeropuerto. No usar el censo en pruebas previas a su publicación. Quedan pendientes la cobertura minera regional, conectividad terrestre, feriados, variables macroeconómicas y costos comerciales.

## Reproducción

Desde la raíz, con Python 3.10 y un entorno virtual activo, ejecutar:

```sh
python3 -m pip install -r requirements.txt
# Solo si faltan los datos locales, descarga la última versión disponible
sh descargar.sh
shasum -a 256 -c fuentes.sha256
python3 auditoria.py
```

Las fuentes cambian con cada actualización. Si las huellas difieren, los resultados pueden variar. La salida original está en auditoria.txt. Los archivos de fuentes se excluyen de Git.
