# Cómo estudiar una oportunidad de expansión

Este documento describe la etapa inicial del modelo SQL, con horizonte anual. La [evaluación final](../notebooks/06_backtesting.ipynb) compara seis estrategias con cinco rutas por semestre.

¿Elegir rutas con muchos pasajeros y poca competencia permite identificar más rutas que superen la variación nacional al año siguiente? El resultado sirve para priorizar estudios comerciales. La unidad observada es un pasajero de pago por tramo. Una persona con conexiones puede aparecer en varios tramos.

## 1. Arquitectura y recorrido de una cifra

DuckDB permite consultar los CSV con SQL y guardar la base en un archivo local. Con 18.747 filas en la tabla central, un servidor añadiría trabajo de instalación sin resolver una necesidad actual. Python ejecuta las etapas, verifica resultados y prepara exportaciones.

```mermaid
flowchart TD
    A[CSV histórico y mensual de la JAC] --> B[prep.jac · filas originales seleccionadas]
    B --> C[prep.unificada · corte y equivalencias]
    C --> D[modelo · estrella de tráfico]
    D --> E[analisis · cuotas y series por ruta]
    E --> F[Ranking y prueba histórica]
    E --> G[Pronóstico estacional y errores]
    D --> H[Controles y exportación CSV]
    F --> H
    G --> H
```

1. **Preparar** con [01_modelo.sql](../sql/01_modelo.sql). Usamos 2017–2021 del histórico y desde 2022 del mensual. Antes de entregar resultados comparamos los totales domésticos superpuestos de 2022–2025 por mes, grupo y sentido. Así evitamos contar dos veces el mismo período.
2. **Calcular** con [02_evaluacion.sql](../sql/02_evaluacion.sql). Las candidatas se deciden solo con años anteriores. El resultado posterior se une por separado.
3. **Evaluar** con [03_metricas.sql](../sql/03_metricas.sql). Separamos el desempeño comercial relativo, el crecimiento absoluto y el error mensual.
4. **Verificar** con [construir.py](../construir.py). Se construye en una carpeta temporal. Una validación fallida conserva la entrega anterior. Las huellas SHA-256 permiten distinguir cambios de los archivos insumo.

La bitácora tiene una fila por operación y los KPI de capacidad se informan por aerolínea, mes y ámbito. Vincularlos directamente a cada tramo repetiría cifras. Si los incorporamos, cada fuente tendrá su propia tabla de hechos y compartirá solo las dimensiones compatibles. Para frecuencias habrá que filtrar actividad y homologar códigos y horarios antes de agregar despegues.

## 2. Modelo en estrella

```mermaid
erDiagram
    dim_mes ||--o{ f_trafico : mes
    dim_grupo ||--o{ f_trafico : grupo
    dim_tramo ||--o{ f_trafico : tramo
    dim_mes {
        date mes PK
        int anio
        int numero
    }
    dim_grupo {
        string grupo PK
    }
    dim_tramo {
        string tramo PK
        string origen
        string destino
        string ruta
        boolean incluye_scl
    }
    f_trafico {
        date mes PK,FK
        string grupo PK,FK
        string tramo PK,FK
        bigint pax
    }
```

Cada fila de hechos resume un mes, un grupo empresarial y un sentido. La clave compuesta impide duplicarlos. El mes se representa por su primer día. Usar grupo reúne códigos como LA y LU en LATAM. En preparación se puede recuperar el operador. La dimensión de grupo contiene la lista única de nombres para filtrar el modelo.

`SCL>CJC` y `CJC>SCL` son dos tramos de la ruta `CJC-SCL`. El orden alfabético da una clave estable. Para comprobarlo, abrir la base generada y ejecutar:

```sql
SELECT tramo, sum(pax) AS pasajeros
FROM modelo.f_trafico JOIN modelo.dim_tramo USING (tramo)
WHERE ruta='CJC-SCL' AND year(mes)=2025
GROUP BY tramo ORDER BY tramo;
```

La suma de ambos sentidos es 2.284.480. Para medir competencia calculamos la cuota de cada grupo en ese total y sumamos los cuadrados de las cuotas entre 0 y 1. El HHI anual de esta ruta es 0,4585. Si un único grupo tuviera todo el tráfico sería 1. Los ocho pasajeros de DAP pesan muy poco. El HHI se recalcula para cada período y mercado, igual que las cuotas.

**Equivalencias provisionales.** La JAC usa 700 y CPP para Pica, 600 y TNM para Antártica Chilena, 601 y DPB para Bahía Inútil. Asociamos esos códigos por coincidencia de localidad y sucesión temporal al cambiar de archivo. Conservamos los originales en `prep.unificada`. Esto requiere validación aeroportuaria antes de geolocalizar. El código 612 figura como sobrevuelo y se excluye de las candidatas, manteniendo los totales originales.

**Cobertura.** La vista ruta_mes cruza el calendario con todos los pares conocidos. Un mes sin fila queda en NULL, incluso antes de la primera aparición. Una fila con cero pasajeros de pago puede corresponder a otro servicio. Solo un valor positivo acredita tráfico de pago. El panel completo sirve para detectar huecos. La elegibilidad exige tráfico previo para impedir que el conocimiento de rutas futuras afecte la selección.

**Uso en Power BI.** Importar los cuatro CSV de modelo con mes como fecha y las claves de tramo y grupo como texto. Crear las tres relaciones 1 a muchos del diagrama con filtro desde las dimensiones. Sumar pax. Mantener los resúmenes anuales y de evaluación como tablas independientes. No enlazar ruta_anio con los tramos por ruta porque cada par tiene hasta dos sentidos. Los CSV usan coma como separador y punto decimal.

## 3. Protocolo de comparación

Para cada año objetivo T, seleccionar las rutas con pasajeros positivos los 24 meses de T−2 y T−1. Esta decisión deja fuera las aperturas y servicios estacionales. Se estudiarán por separado. Calcular en T−1 las posiciones ascendentes por volumen y HHI, promediando posiciones empatadas. Dividir por el número de candidatas y multiplicar por 100.

- **Volumen** usa solo la posición relativa de pasajeros.
- **Mixto** promedia ambas posiciones con pesos iguales para probar el aporte de la concentración. Una puntuación de 80 no equivale a una probabilidad del 80 %. Los empates finales se resuelven por código de ruta.
- **Acierto** significa que la variación anual de la ruta supera estrictamente la variación nacional. El mercado incluye todas las rutas. Se comparan las diez primeras de cada estrategia. El resumen informa evaluables, crecimientos positivos y discontinuidades. Si todo el año falta, el resultado queda desconocido. Si faltan meses, comparamos las sumas informadas y marcamos la discontinuidad.

| Año objetivo | Volumen | Mixto | Rutas discontinuas entre las diez de cada estrategia, volumen / mixto |
|---|---:|---:|---:|
| 2019 | 4 | 5 | 0 / 0 |
| 2020 | 2 | 3 | 1 / 4 |
| 2021 | 5 | 4 | 0 / 0 |
| 2022 | 5 | 4 | 0 / 0 |
| 2023 | 4 | 6 | 0 / 0 |
| 2024 | 3 | 5 | 0 / 0 |
| 2025 | 2 | 3 | 0 / 0 |

En 2020 ninguna de las seleccionadas creció. El mercado cayó un 57,42 %. Si se cuentan solo los aciertos de rutas continuas, ambas estrategias logran dos ese año. En 2025 el método mixto tuvo tres aciertos relativos, pero solo dos rutas crecieron. Por eso conviene ver ambas columnas.

```sql
SELECT objetivo, estrategia, aciertos, crecen, discontinuas
FROM analisis.resumen_ranking ORDER BY objetivo, estrategia;
```

## 4. Pronóstico y próximos experimentos

Para cada candidata repetimos los pasajeros del mismo mes del año previo. El MAE es el promedio de los errores absolutos en pasajeros. El WAPE divide la suma de errores absolutos por el volumen observado. Se calcula sobre meses informados, incluidos ceros, y por separado sobre rutas positivas durante toda la prueba. Esta segunda medición depende de lo ocurrido después y solo sirve para diagnosticar sensibilidad. En 2025 faltaron nueve observaciones mensuales. El WAPE observado fue 10,71 % y el de rutas continuas 10,67 %.

El ranking anual excluye 2026 de la evaluación porque faltaba diciembre. El pronóstico lo evalúa solo hasta noviembre. Todos los años ya explorados son retrospectivos. Las series revisadas no reconstruyen qué se sabía el día de publicación.

Antes de probar más pesos, fijar un criterio de éxito comercial y una fecha de decisión que respete el retraso de publicación. Evaluar por separado rutas sin Santiago, años de pandemia y rutas con interrupciones. Para añadir crecimiento, estabilidad y pronóstico, comparar cada incorporación contra ambas reglas actuales y reservar períodos nuevos para una prueba independiente. Un HHI alto también puede reflejar barreras de entrada. Faltan precios, costos, capacidad por ruta y demanda de pasajeros con conexión para evaluar viabilidad comercial.
