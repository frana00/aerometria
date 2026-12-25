# Qué compartir de Aerometría

## Procedencia y permisos

El análisis usa [Tráfico Aéreo de la Junta de Aeronáutica Civil de Chile](https://datos.gob.cl/dataset/trafico-aereo). La [ficha de metadatos del portal](https://datos.gob.cl/api/3/action/package_show?id=trafico-aereo) consultada el 25 de diciembre de 2026 declara `license_id = cc-zero`. Los recursos usados son Tráfico Aéreo Mensual Histórico y Tráfico Aéreo Mensual. Los enlaces de descarga están en [descargar.sh](../descargar.sh). Las huellas de los insumos del corte están en [fuentes.sha256](../fuentes.sha256).

[CC0](https://creativecommons.org/publicdomain/zero/1.0/deed.es) permite copiar, transformar y redistribuir estos datos, incluso con fines comerciales. Se conserva la atribución para que el análisis sea verificable. La designación de los datos no concede derechos sobre marcas, privacidad o materiales externos. Proyecto independiente sin respaldo institucional. Cada fuente nueva requiere revisar sus propios términos.

## Contenido previsto para el repositorio

- Código propio de procesamiento y análisis, documentación, notebook ejecutado y gráficos propios. La licencia del código queda por decidir por su titular. CC0 se refiere a los datos fuente.
- [ruta_mes.csv](../datos/eda/ruta_mes.csv) reúne ambos sentidos por par y mes. Incluye filas generadas para meses sin registro, con pasajeros vacíos. La tabla cubre enero de 2017 a noviembre de 2026.
- [cuotas.csv](../datos/eda/cuotas.csv) agrega por año, par y grupo con pasajeros de pago positivos. La cuota es la fracción del tráfico del par. En 2026 comprende solo once meses.
- [grupo_mes.csv](../datos/eda/grupo_mes.csv) reúne pasajeros por mes, ruta y grupo empresarial. Incluye ceros informados. Las combinaciones sin registro se identifican en el notebook de competencia al cruzar con el calendario de la ruta. [Huella del agregado mensual](../datos/eda/grupo_mes.sha256).
- [Huellas de los dos primeros archivos](../datos/eda/datos.sha256) y [método de transformación](metodologia.md). Los agregados no contienen datos de viajeros, matrículas de aeronaves ni identificadores de vuelos.

## Operaciones aéreas

El tercer notebook añade [Operaciones de Aeronaves](https://datos.gob.cl/dataset/operaciones-aeronaves) y [Dimensiones Aeronáuticas](https://datos.gob.cl/dataset/dimensiones-aeronauticas). Las dos fichas [de operaciones](https://datos.gob.cl/api/3/action/package_show?id=operaciones-aeronaves) y [de dimensiones](https://datos.gob.cl/api/3/action/package_show?id=dimensiones-aeronauticas) declaran CC0. Se conservan las [huellas de los cuatro insumos](../operaciones.sha256).

Se comparte [despegues.csv](../datos/eda/despegues.csv) y su [huella](../datos/eda/despegues.sha256). El archivo cuenta despegues por mes local, par, grupo y modelo en siete rutas de Concepción durante 2023–2025. Las categorías ajenas a los cuatro grupos identificados se agrupan como OTROS. Se excluyen fechas exactas, números de vuelo, matrículas y códigos individuales de operador. El script [preparar_operaciones.py](../preparar_operaciones.py) se ejecuta desde la raíz con los insumos descargados. Valida códigos y duplicados antes de exportar los resultados de [bitacora.sql](../sql/operaciones/bitacora.sql).

## Qué queda local

Los archivos originales se mantienen fuera de Git por tamaño, trazabilidad y alcance del EDA. La base DuckDB, exportaciones adicionales y archivos de trabajo se regeneran. También se excluyen credenciales, copias del portal, boletines, informes de terceros y checkpoints de Jupyter. El notebook no incorpora marcas gráficas. Los KPI de capacidad no intervienen en los tres primeros notebooks.

## Antes de publicar una actualización

1. Comprobar la licencia y la fecha de cada fuente. Si cambia el corte, revisar controles y conclusiones antes de regenerar las huellas.
2. Ejecutar desde cero, comprobar que las figuras y tablas concuerdan con el texto y revisar salidas y metadatos en busca de rutas privadas, errores o secretos.
3. Inspeccionar el listado de archivos y las diferencias preparadas en Git. Las reglas de exclusión no eliminan archivos ya versionados.

## Pronósticos

El cuarto notebook utiliza el mismo agregado mensual de tráfico de la JAC. Se incluyen las figuras y las métricas calculadas. Las proyecciones son estimaciones propias de tráfico de pago de 34 pares, con corte en noviembre de 2026. No son cifras oficiales ni una estimación de todo el mercado. Los tres CSV generados en `salida/pronosticos/` se mantienen fuera de Git y se regeneran al ejecutar el notebook. La prueba usa series históricas revisadas y meses ya vistos en los análisis descriptivos.

## Prioridades comerciales

El quinto notebook reutiliza los agregados mensuales de pasajeros y de grupos. Las figuras y las tablas muestran cálculos exploratorios propios. Los pesos representan hipótesis y los escenarios no constituyen recomendaciones de inversión. Los archivos de prioridades, seguimiento, normalización y pesos se regeneran en `salida/oportunidades/` y quedan fuera de Git. No se utilizaron datos internos de aerolíneas.

## Evaluación histórica

El [sexto notebook](../notebooks/06_backtesting.ipynb) consume los agregados de tráfico mensual por par y grupo. El resultado principal compara 55 selecciones por estrategia en 11 cortes. En la regla de crecimiento solo 54 tienen datos completos. Los ensayos de retraso y de eliminación del crecimiento proyectado son controles complementarios. Los resultados no constituyen validación prospectiva, recomendación de inversión ni estimación de ingresos.

Los seis archivos locales de `salida/backtesting/` incluyen todas las posiciones con sus indicadores y resultados, las primeras cinco por regla y fecha, los dos controles, el resumen y la matriz de aciertos. Se regeneran al ejecutar el notebook y quedan fuera de Git. Las figuras se guardan en `docs/figuras/` para su lectura en el README.

## Informe de Power BI

El modelo incluye agregados y resultados de los seis análisis, además de siete coordenadas del catálogo de la JAC. Las consultas M incorporan CSV comprimidos que cualquiera puede extraer, incluso si las columnas están ocultas. La vista web contiene una copia legible. Revisar el contenido de ambos al cambiar las fuentes. El mapa nativo puede consultar servicios externos. Se excluyen de Git las cachés de Desktop, preferencias locales, archivos PBIX, ZIP y la vista HTML generada. La captura del README pertenece a la versión web.
