# Aerometría en Power BI

**¿Qué rutas merece la pena estudiar y cuánta confianza podemos tener en ese orden?** El informe conecta el tráfico observado con una selección comercial y comprueba cómo habría funcionado esa selección en el pasado.

## Abrir el informe

- **En macOS o Windows**, abre `Aerometria.html` en el navegador. Es una versión independiente que funciona sin conexión. Comparte los agregados con el informe, aunque usa JavaScript y tiene diferencias de diseño y filtros. Por ejemplo, en Operaciones permite elegir una ruta donde Desktop ofrece aeronave.
- **Para editar en Windows**, extrae el ZIP completo o conserva juntas las carpetas `Aerometria.Report` y `Aerometria.SemanticModel` junto a `Aerometria.pbip`. Abre este último con una versión reciente de [Power BI Desktop](https://learn.microsoft.com/en-us/power-bi/fundamentals/desktop-get-the-desktop). Si tu versión lo requiere, habilita las funciones de proyectos y formato mejorado de informes en las opciones de vista previa y reinicia. Pulsa **Inicio → Actualizar** para cargar la instantánea. Guarda una copia si quieres experimentar.
- **Para revisar el código**, abre [Medidas.dax](Medidas.dax). Es un catálogo de 45 medidas ya incluidas en el modelo. Si practicas en otro archivo, usa **Modelado → Nueva medida** para cada definición y crea primero sus dependencias.

La estructura del informe se contrastó con los esquemas JSON de Microsoft. Se revisaron los datos incorporados y las referencias a campos. Queda pendiente abrir y actualizar en Desktop, comprobar Power Query y DAX en su motor y revisar el diseño nativo. La vista web se probó por separado en Chrome.

## 1. Modelar desde la pregunta

Antes de dibujar un gráfico, completa la frase «una fila representa…». Si cruzamos el tráfico de una ruta con cinco escenarios por el código de ruta, repetimos sus pasajeros cinco veces. Por eso cada hecho conserva su nivel de detalle.

| Tabla de hechos | Una fila representa | Qué agregar |
|---|---|---|
| Trafico | Par, grupo y mes con pasajeros de pago positivos | Sumar pasajeros |
| Operaciones | Par, grupo, año y aeronave en la muestra de CCP | Sumar despegues |
| Prioridades | Par y escenario al cierre de noviembre de 2026 | Leer un puntaje por par y escenario |
| Errores | Par, mes de prueba y algoritmo | Calcular errores dentro de cada algoritmo |
| Pronosticos | Par y mes futuro | Sumar estimaciones centrales |
| Pruebas | Par seleccionado por una regla en un corte | Contar resultados observables |

En **Vista de modelo** busca las nueve relaciones. El lado **1** contiene claves únicas y el lado **muchos** admite repeticiones. El filtro viaja desde la dimensión hacia los hechos en una sola dirección.

| Dimensión y clave | Tablas que reciben el filtro |
|---|---|
| Rutas[Par] | Las seis tablas de hechos |
| Grupos[Grupo] | Trafico y Operaciones |
| Meses[Mes] | Trafico |

Usa `Rutas[Ruta]` para mostrar el nombre y `Rutas[Par]` como clave estable en ambos sentidos. Ordena `Meses[Nombre]` por `Meses[Mes]` para que abril siga a marzo. Esta dimensión compara perfiles de doce meses. Para analizar días o ventanas móviles arbitrarias habría que ampliar el calendario.

**Corte y Escenarios quedan desconectadas**. Funcionan como controles. Una medida lee la opción y decide dónde aplicarla. Así se puede pedir 2026 y seguir consultando 2025. El año de tráfico tampoco recorta la prueba histórica ni la proyección futura. Los filtros de cada página son locales.

### Qué ocurre al actualizar

En [el modelo semántico](Aerometria.SemanticModel/model.bim) cada tabla tiene una consulta M. `Text.Combine` reúne fragmentos de texto, `Binary.FromText` decodifica Base64 y `Binary.Decompress` recupera el CSV comprimido. Después, `Csv.Document` lee UTF-8, `Table.PromoteHeaders` toma los encabezados y `Table.TransformColumnTypes` interpreta los decimales con punto. Los campos vacíos opcionales pasan a nulos. El informe usa formato regional chileno.

Actualizar vuelve a leer los datos incluidos. Para incorporar otro mes hay que recalcular los análisis y revisar los cortes, títulos y controles. Los datos son extraíbles. Mantén fuera de este flujo cualquier dato privado.

## 2. Mercado nacional · comparar períodos equivalentes

Pon el año del selector en 2025. La tarjeta debería mostrar **16.108.293** pasajeros en 59 pares. La línea compara meses equivalentes y las barras ordenan grupos por volumen. La tabla permite encontrar qué mercados explican el cambio.

```dax
Año activo = SELECTEDVALUE(Corte[Anio], 2025)

Pasajeros =
VAR y = [Año activo]
RETURN CALCULATE(SUM(Trafico[Pax]), Trafico[Anio] = y)

Año previo comparable =
VAR y = [Año activo]
VAR limite = IF(y = 2026, 11, 12)
RETURN CALCULATE(SUM(Trafico[Pax]), Trafico[Anio] = y - 1, Trafico[Mes] <= limite)

Variación anual =
IF(NOT ISBLANK([Pasajeros]),
   DIVIDE([Pasajeros] - [Año previo comparable], [Año previo comparable]))
```

Una **medida** se calcula de nuevo en cada contexto. En una tarjeta cuenta todo lo seleccionado. En la fila de Calama recibe además el filtro de esa ruta. `VAR` guarda un valor local y `CALCULATE` cambia los filtros del cálculo. `SELECTEDVALUE` usa 2025 si falta una selección única. `DIVIDE` devuelve vacío si falta la base o vale cero.

**Prueba** con 2026. Hay 14.347.772 pasajeros entre enero y noviembre frente a 14.690.164 en esos mismos meses de 2025. La caída es 2,33 %. Incluir diciembre solo en la base exageraría la caída. En 2017 falta el año anterior. Una variación vacía es esperable.

## 3. Competencia · revisar el denominador

```dax
Cuota de grupo =
DIVIDE([Pasajeros], CALCULATE([Pasajeros], REMOVEFILTERS(Grupos)))
```

En una barra de SKY, el numerador cuenta sus pasajeros. El denominador quita el grupo y conserva la ruta, la red y el período. El HHI suma el cuadrado de cada cuota con `SUMX` y `POWER`. Dos grupos iguales dan 0,50 y uno solo da 1. En 2025 el HHI conjunto es aproximadamente 0,471. La tarjeta recalcula las cuotas agregadas, por lo que promediar la columna de HHI por ruta daría otra respuesta.

**Prueba** con Santiago – Rapa Nui. Compara el número de grupos, las cuotas y la serie mensual. La concentración describe la distribución observada. Por sí sola no demuestra que otro operador pueda entrar con éxito.

## 4. Operaciones · separar pasajeros y tramos

El mapa ubica el otro extremo de siete conexiones de Concepción. La barra mide despegues en ambos sentidos. El gráfico anual permite distinguir el cambio por grupo. La muestra de LATAM, SKY y JetSMART suma **42.700 despegues** en 2023–2025. El mapa nativo puede requerir habilitación y acceso a un servicio externo de mapas. Las barras permiten consultar el volumen sin él.

```dax
Despegues = SUM(Operaciones[Vuelos])

Familia A321 =
DIVIDE(CALCULATE([Despegues],
       KEEPFILTERS(Operaciones[Avion] IN {"A321","A21N"})), [Despegues])
```

`KEEPFILTERS` intersecta la familia de aviones con la selección vigente. Sin filtros, la familia representa el 34,93 % de los despegues. Un pasajero puede viajar con escala sin cambiar de avión. Dividir tráfico por despegues tampoco proporciona el factor de ocupación, que requiere información de capacidad.

## 5. Prioridades · explicar el primer puesto

```dax
Estrategia activa = SELECTEDVALUE(Escenarios[Escenario], "Equilibrado")

Puntos =
VAR s = [Estrategia activa]
RETURN IF(HASONEVALUE(Rutas[Par]),
          CALCULATE(MAX(Prioridades[Nota]), Prioridades[Escenario] = s))
```

El notebook 05 normaliza cada criterio. El generador multiplica esos valores por los pesos de cada escenario y contrasta los puestos con el notebook. En Equilibrado, volumen pesa 25 %, crecimiento, HHI y proyección pesan 20 % cada uno, y variabilidad y WAPE pesan 7,5 % cada uno. `MAX` recupera la única nota del par y escenario. `HASONEVALUE` evita sumar puntajes en el total.

**Prueba** cambiando Equilibrado por Sin HHI. Entre 33 candidatas, Santiago – Rapa Nui lidera con 75,86 puntos y Santiago – Calama toma el primer puesto al retirar la concentración y redistribuir su peso. El cambio revela sensibilidad al criterio de competencia. Al filtrar por red se conserva el puesto nacional. Para evaluar rentabilidad aún faltarían tarifas, costos y capacidad.

## 6. Predicción · distinguir error histórico y futuro

```dax
WAPE =
IF(HASONEVALUE(Errores[Algoritmo]),
   DIVIDE(SUM(Errores[Absoluto]), SUM(Errores[Real])))
```

Cada modelo se compara con los mismos valores reales. La condición evita mezclar algoritmos. Sumamos errores absolutos antes de dividir para que los mercados grandes tengan más influencia. El **6,29 % de SARIMA** equivale a unos 6,29 pasajeros de error absoluto acumulado por cada 100 observados en junio–noviembre de 2026 sobre 33 pares. MAE expresa el error medio en pasajeros por par y mes. RMSE penaliza especialmente los errores grandes.

La línea proyecta **8.158.973 pasajeros en 34 pares** para diciembre de 2026 a mayo de 2027. Selecciona un par para ver sus bandas empíricas. Sumar extremos de bandas individuales ignoraría cómo varían juntos los errores. Una ruta con proyección puede carecer de evaluación histórica.

## 7. Backtesting · comprobar la decisión

```dax
Evaluables = COUNT(Pruebas[Acierto])

Aciertos = SUM(Pruebas[Acierto])

Tasa de aciertos = DIVIDE([Aciertos], [Evaluables])
```

Cada una de seis reglas seleccionó cinco rutas en once cortes. Un 1 indica que el par superó la variación nacional del semestre siguiente. Un 0 indica que no la superó. Un vacío indica que faltan datos. `COUNT` cuenta unos y ceros. `SUM` suma los aciertos. Una ruta que cae 1 % cuando el país cae 3 % acierta aunque pierda pasajeros. La columna de crecimiento positivo permite distinguir ambas preguntas.

| Regla | Aciertos | Evaluables | Tasa |
|---|---:|---:|---:|
| Equilibrado | 41 | 55 | 74,55 % |
| Volumen | 31 | 55 | 56,36 % |
| Crecimiento | 33 | 54 | 61,11 % |

La diferencia de **18,18 puntos porcentuales** se calcula antes de redondear. Al seleccionar una red, revisa primero cuántas elecciones quedan por regla. Las líneas muestran recuentos y las barras muestran tasas. El filtro conserva las decisiones históricas. Un mismo par puede repetirse y los datos históricos fueron revisados. La ventaja observada necesita comprobación prospectiva.

## Reproducir y verificar

En el repositorio completo, sigue el README principal para obtener `fuentes/dim.aeropuerto.csv`, preparar los agregados y ejecutar los notebooks 04, 05 y 06. Desde la raíz de Aerometría, con las dependencias instaladas, ejecuta lo siguiente en una copia de trabajo. El generador sobrescribe las definiciones, el catálogo y el HTML. Respalda antes las ediciones hechas en Desktop.

```sh
python3 powerbi/generar.py
python3 powerbi/verificar.py
```

El segundo comando también funciona con el paquete extraído desde la carpeta que contiene `powerbi`, usando solo la biblioteca estándar de Python. Comprueba claves, campos, posiciones de los objetos y cifras de referencia leyendo los CSV comprimidos. En Desktop contrasta los resultados de cada ejercicio después de actualizar. Referencias de Microsoft sobre [modelos de proyecto](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-dataset) y [definiciones de informes](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-report).

Fuente de tráfico y aeropuertos · [Junta de Aeronáutica Civil de Chile](https://datos.gob.cl/dataset/trafico-aereo). Cálculos y proyecciones propios. Proyecto independiente.
