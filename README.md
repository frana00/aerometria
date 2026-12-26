# Aerometría · Selección de rutas aéreas en Chile

**Si solo pudiera estudiar cinco rutas aéreas por semestre, ¿bastaría con elegir las de más pasajeros?**

En los once semestres que reconstruí, no. Combinar seis indicadores acertó en **41 de 55 selecciones**. Elegir las rutas con más pasajeros acertó en **31 de 55**.

**[Explorar los resultados](https://frana00.github.io/datos/aerometria/#backtesting)** · [Ver el análisis en Python](notebooks/06_backtesting.ipynb) · [Revisar SQL](sql/01_modelo.sql) · [Power BI y DAX](powerbi/README.md)

## Por qué me lo pregunté

Me interesa la industria aérea y quería entender cómo se decide qué rutas merecen atención. Empecé por lo más obvio, las que mueven más pasajeros, y quise comprobar si bastaba.

## Las preguntas y lo que encontré

### ¿Combinar indicadores acierta más que mirar solo el volumen?

Sí en este período. La estrategia equilibrada ganó en siete semestres y empató en cuatro. La diferencia fue de **18,18 puntos porcentuales** antes del redondeo.

[![Aciertos por semestre para seis estrategias de selección de rutas](docs/figuras/backtesting_estrategias.png)](notebooks/06_backtesting.ipynb)

| Estrategia | Aciertos | Tasa |
| --- | ---: | ---: |
| Equilibrada, con seis indicadores | 41 de 55 | 74,55 % |
| Solo volumen | 31 de 55 | 56,36 % |

### ¿Y si los datos llegan con un mes de retraso?

Al simularlo, la estrategia equilibrada baja de 41 a 38 aciertos. Elegir por volumen se mantiene en 31.

### ¿Qué ruta estudiaría primero?

Con datos hasta noviembre de 2026, Santiago–Rapa Nui lidera la clasificación equilibrada entre 33 candidatas. Al quitar la concentración de mercado cae al octavo lugar y Santiago–Calama queda primera. El primer puesto depende mucho de ese indicador. [Comparar escenarios](https://frana00.github.io/datos/aerometria/#oportunidades)

## Mi conclusión

Usaría la estrategia equilibrada para decidir qué rutas estudiar primero. En Rapa Nui empezaría por las barreras de entrada, porque la presencia de un solo grupo aéreo no basta para hablar de una oportunidad.

**Lo que no puedo afirmar.** Los aciertos no indican si una ruta es rentable. Para estimarlo harían falta tarifas, capacidad y costos. Los datos son revisados y elegí el modelo y los pesos después de explorar la serie, así que queda por comprobar si la ventaja se mantiene en decisiones futuras.

## Cómo medí un acierto

Con datos públicos de la Junta de Aeronáutica Civil de Chile, reconstruí once decisiones entre mayo de 2021 y mayo de 2026. En cada corte, cada estrategia eligió cinco pares de localidades con la información histórica disponible en la serie hasta ese mes. Las rutas pueden repetirse entre cortes.

Comparé el tráfico de pago de los seis meses siguientes con el de los mismos meses del año anterior. Conté un acierto si la variación del par superó a la nacional. Una ruta que cae un 1 % cuando el mercado cae un 3 % cumple ese criterio.

[Resultados y gráficos de cada análisis](docs/resultados.md)

## Cómo construí el análisis

| Pregunta | Evidencia y herramientas |
| --- | --- |
| ¿Qué tráfico es comparable? | [Modelo SQL en DuckDB](sql/01_modelo.sql) y [mercado chileno](notebooks/01_mercado_chileno.ipynb). Comparé 8.165 combinaciones comunes de las dos fuentes y agrupé ambos sentidos de cada par. |
| ¿Cómo se reparte el mercado? | [Competencia](notebooks/02_competencia_rutas.ipynb). Calculé cuotas y concentración por grupo aéreo y ruta. |
| ¿Qué explica un cambio en los vuelos? | [Operaciones](notebooks/03_operaciones_aereas.ipynb). Contrasté pasajeros y despegues de siete conexiones de Concepción. |
| ¿Qué modelo pronostica mejor? | [Predicción](notebooks/04_prediccion_demanda.ipynb). Comparé cinco modelos en 33 rutas. SARIMA obtuvo un error absoluto ponderado de 6,29 % frente al 7,41 % de la referencia estacional. |
| ¿Cuánto influyen los pesos? | [Oportunidades](notebooks/05_oportunidades_comerciales.ipynb). Combiné volumen, crecimiento, concentración, proyección, variabilidad y error histórico. Probé 5.000 variaciones de los pesos. |
| ¿Cómo se comportaron las estrategias? | [Backtesting](notebooks/06_backtesting.ipynb). Reconstruí once cortes y comparé seis reglas bajo el mismo criterio. |
| ¿Cómo explorar los resultados? | [Modelo de Power BI](powerbi/README.md) y [45 medidas DAX](powerbi/Medidas.dax). La vista web independiente permite filtrar los resultados en el navegador. La ejecución nativa del proyecto PBIP sigue pendiente de comprobación en Desktop. |

<details>
<summary>Vista previa del panel web y controles de calidad</summary>

![Mercado nacional en 2025 en la versión web](docs/figuras/vista_aerometria.png)

Para revisar los agregados, relaciones, campos del informe y resultados principales sin instalar dependencias, ejecuta desde la raíz del proyecto

```sh
python3 powerbi/verificar.py
```

</details>

## Reproducir el proyecto

[Fuentes y permisos](docs/publicacion.md) · [Arquitectura y piloto SQL](docs/metodologia.md) · [Auditoría inicial](docs/piloto.md)

El corte incluye tráfico hasta noviembre de 2026. Los datos preparados permiten empezar directamente por el notebook 06. Para abrir el informe de Power BI, conserva juntas las carpetas del modelo y del informe. Sigue la [guía del proyecto](powerbi/README.md).

### Ejecutar el análisis exploratorio

Los cuatro agregados necesarios están en `datos/eda/`. Desde la raíz del proyecto, con Python 3.10 y un entorno virtual activo, ejecutar

```sh
python3 -m pip install -r requirements-prediccion.txt
python3 -m jupyterlab notebooks/
```

Para ejecutar solo los tres primeros notebooks basta con `requirements-eda.txt`. El cuarto usa únicamente `ruta_mes.csv` y su huella en `datos.sha256`. Genera tres CSV locales en `salida/pronosticos/`. El quinto recalcula el pronóstico a partir de `ruta_mes.csv`, utiliza `grupo_mes.csv` para las cuotas y guarda cuatro tablas en `salida/oportunidades/`. El sexto utiliza las mismas fuentes agregadas y exporta seis tablas a `salida/backtesting/`. Ambos pueden ejecutarse sin correr los notebooks anteriores.

Seleccionar el kernel del entorno y ejecutar todas las celdas en orden. Cada notebook consulta los CSV con DuckDB en memoria. No requiere conexión a los servidores de la JAC ni la base local. Para regenerar los cuatro agregados desde el corte original, ejecutar `python3 preparar_eda.py` y `python3 preparar_operaciones.py` después de descargar las fuentes y construir el modelo. Los archivos de la JAC se actualizan y pueden diferir del corte.

### Modelo SQL inicial

La primera versión ejecutable usa SQL en DuckDB para comparar estrategias de selección de rutas y pronósticos mensuales. [Guía de arquitectura, modelo y decisiones](docs/metodologia.md).

Con las dependencias instaladas y los dos CSV de tráfico en `fuentes/`, ejecutar `python3 construir.py`. La base y las tablas exportadas quedan en `salida/`. Las instrucciones de descarga están en la [auditoría inicial](docs/piloto.md). Los controles verifican el corte actual. Investigar cualquier revisión antes de actualizar los valores de referencia.
