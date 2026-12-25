"""Desde la raíz de Aerometria: python3 powerbi/generar.py. Genera el corte local PBIP."""
import base64, gzip, json, uuid, hashlib
from pathlib import Path
import pandas as pd
import numpy as np

P=Path(__file__).resolve().parent
A=P.parent
S=A/'salida'
D=A/'datos/eda'
R=P/'Aerometria.Report'
B=P/'Aerometria.SemanticModel'
F=R/'definition'
def guardar(file,data):
    file.parent.mkdir(parents=True,exist_ok=True)
    file.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def leer(p):
    return pd.read_csv(p)
def clave(s):
    return str(uuid.uuid5(uuid.NAMESPACE_URL,'aerometria/'+s))
def id20(s):
    return clave(s).replace('-','')[:20]

# Agregados de los seis notebooks. Una fila conserva el grano de su propia fuente.
t=leer(D/'grupo_mes.csv')
t=t[t.pax>0].copy()
t['Anio']=t.mes.str[:4].astype(int)
t['Mes']=t.mes.str[5:7].astype(int)
t=t[['Anio','Mes','ruta','grupo','pax']].rename(columns={'ruta':'Par','grupo':'Grupo','pax':'Pax'})
o=leer(D/'despegues.csv')
o=o[o.grupo.isin(['JETSMART','LATAM','SKY'])].copy()
o['Ejercicio']=o.mes.str[:4]
o=o[['Ejercicio','ruta','grupo','aeronave','despegues']]
o.columns=['Ejercicio','Par','Grupo','Avion','Vuelos']
o=o.groupby(['Ejercicio','Par','Grupo','Avion'],as_index=False,dropna=False).Vuelos.sum()
a=leer(S/'oportunidades/prioridades.csv').set_index('ruta')
norm=leer(S/'oportunidades/normalizacion.csv').set_index('ruta')
w=leer(S/'oportunidades/pesos.csv').set_index('criterio')
esc=[]
for s in w:
    z=a[['volumen','crecimiento','hhi','proyeccion','wape','variabilidad','lider']].copy()
    z['Escenario']=s
    z['Puesto']=a['puesto_'+s]
    z['Nota']=norm @ (w[s]/100)
    assert z.sort_index().Nota.rank(ascending=False,method='first').eq(z.Puesto).all()
    esc.append(z.reset_index())
q=pd.concat(esc,ignore_index=True)
q.columns=['Par','Volumen','Crecimiento','HHI','Proyeccion','Error','Variabilidad','Lider','Escenario','Puesto','Nota']
for col in ['Crecimiento','Proyeccion','Error','Variabilidad']: q[col]/=100
f=leer(S/'pronosticos/proyeccion_2026-12_2027-05.csv')[['ruta','mes','estimacion','inferior','superior']]
f.columns=['Par','Periodo','Central','Baja','Alta']
f.Periodo=f.Periodo.str[:7]
e=leer(S/'pronosticos/evaluacion_mensual.csv').query("etapa=='prueba'").melt(
    id_vars=['ruta','mes','pax'],value_vars=['Estacional','Holt-Winters','SARIMA','Random Forest','XGBoost'],
    var_name='Algoritmo',value_name='Estimado')
e['Absoluto']=(e.Estimado-e.pax).abs()
e['Cuadrado']=e.Absoluto**2
e=e.rename(columns={'ruta':'Par','mes':'Periodo','pax':'Real'})
e.Periodo=e.Periodo.str[:7]
b=leer(S/'backtesting/selecciones.csv')[['ruta','estrategia','corte','puesto','supera','crece','exceso_pp']]
b.columns=['Par','Regla','Corte','Puesto','Acierto','Positivo','Margen']
b.Corte=b.Corte.str[:7]
for col in ['Acierto','Positivo']: b[col]=b[col].map({True:1,False:0}).astype('Int64')
b.Margen=b.Margen/100
r=pd.DataFrame({'Par':sorted(set(t.Par)|set(o.Par)|set(q.Par)|set(e.Par)|set(f.Par)|set(b.Par))})
r['Red']=np.where(r.Par.str.contains('SCL'),'Con Santiago','Sin Santiago')
cat=leer(A/'fuentes/dim.aeropuerto.csv').set_index('iata')
nombres={'SCL':'Santiago','CCP':'Concepción','PMC':'Puerto Montt','IQQ':'Iquique','CJC':'Calama','ANF':'Antofagasta','LSC':'La Serena','ARI':'Arica','ZCO':'Temuco','CPO':'Copiapó','BBA':'Balmaceda','IPC':'Rapa Nui','PUQ':'Punta Arenas','PNT':'Puerto Natales','ZAL':'Valdivia','ZOS':'Osorno','MHC':'Castro','WPU':'Puerto Williams','CPP':'Pica','WPR':'Porvenir','ESR':'El Salvador'}
def nombre(par):
    x,y=par.split('-')
    if y=='SCL': x,y=y,x
    return ' – '.join(nombres.get(i,i) for i in (x,y))
r['Ruta']=r.Par.map(nombre)
def extremo(par):
    if par in set(o.Par):return par.replace('CCP','').strip('-')
r['Destino']=r.Par.map(extremo)
for col,k in [('Latitud','latitud'),('Longitud','longitud')]:
    r[col]=r.Destino.map(cat.loc[r.Destino.dropna().unique(),k])
assert r.Latitud.count()==7 and r.Ruta.is_unique
g=pd.DataFrame({'Grupo':sorted(set(t.Grupo)|set(o.Grupo))})
d=pd.DataFrame({'Mes':range(1,13),'Nombre':'Ene Feb Mar Abr May Jun Jul Ago Sep Oct Nov Dic'.split()})
an=pd.DataFrame({'Anio':list(range(2017,2027))})
sc=pd.DataFrame({'Escenario':w.columns})
tablas={'Rutas':r,'Grupos':g,'Meses':d,'Corte':an,'Escenarios':sc,'Trafico':t,'Operaciones':o,'Prioridades':q,'Pronosticos':f,'Errores':e,'Pruebas':b}
assert len(t)==len(t.drop_duplicates(['Anio','Mes','Par','Grupo']))
assert len(q)==165 and len(e)==990 and len(f)==204 and len(b)==330
assert t.loc[t.Anio==2025,'Pax'].sum()==16108293
assert o.Vuelos.sum()==42700 and b.Acierto.count()==329
assert abs(e.query("Algoritmo=='SARIMA'").Absoluto.sum()/e.query("Algoritmo=='SARIMA'").Real.sum()-.06293231)<.000001
# Modelo semántico en TMSL. La fuente M es una instantánea sin rutas del equipo.
modelo={'culture':'es-CL','defaultPowerBIDataSourceVersion':'powerBI_V3','sourceQueryCulture':'es-CL',
        'tables':[],'relationships':[],'annotations':[{'name':'__PBI_TimeIntelligenceEnabled','value':'0'}]}
M={}
def tabla(nombre,df):
    cols=[];tipos=[];nulos=[]
    for col,dtype in df.dtypes.items():
        tipo,m=('int64','Int64.Type') if pd.api.types.is_integer_dtype(dtype) else ('double','type number') if pd.api.types.is_numeric_dtype(dtype) else ('string','type text')
        obj={'name':col,'dataType':tipo,'sourceColumn':col,'summarizeBy':'none','lineageTag':clave(nombre+'/'+col)}
        if col in ('Latitud','Longitud'):obj['dataCategory']='Latitude' if col=='Latitud' else 'Longitude'
        if nombre=='Meses' and col=='Nombre':obj['sortByColumn']='Mes'
        if (nombre,col) in [('Rutas','Par'),('Meses','Mes'),('Grupos','Grupo')]:obj['isKey']=True
        if nombre in ['Trafico','Operaciones','Prioridades','Pronosticos','Errores','Pruebas'] and col not in ('Ejercicio','Avion','Lider','Periodo','Algoritmo','Regla','Corte'):obj['isHidden']=True
        cols.append(obj)
        tipos.append('{"'+col+'", '+m+'}')
        if df[col].isna().any(): nulos.append('"'+col+'"')
    payload=base64.b64encode(gzip.compress(df.to_csv(index=False,lineterminator='\n').encode(),mtime=0)).decode()
    chunks=',\n        '.join('"'+payload[i:i+12000]+'"' for i in range(0,len(payload),12000))
    exp=['let','    Datos = Text.Combine({',*('        '+chunks).splitlines(),'    }),',
         '    Binario = Binary.Decompress(Binary.FromText(Datos, BinaryEncoding.Base64), Compression.GZip),',
         '    CSV = Csv.Document(Binario, [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
         '    Cabeceras = Table.PromoteHeaders(CSV, [PromoteAllScalars=true]),']
    entrada='Cabeceras'
    if nulos:
        exp.append('    Limpia = Table.ReplaceValue(Cabeceras, "", null, Replacer.ReplaceValue, {'+', '.join(nulos)+'}),')
        entrada='Limpia'
    exp+=['    Tipos = Table.TransformColumnTypes('+entrada+', {'+', '.join(tipos)+'}, "en-US")','in','    Tipos']
    table={'name':nombre,'lineageTag':clave(nombre),'columns':cols,'partitions':[{'name':nombre,'mode':'import','source':{'type':'m','expression':exp}}]}
    modelo['tables'].append(table)
    M[nombre]=table
for nombre,df in tablas.items(): tabla(nombre,df)
for hecho in ('Trafico','Operaciones','Prioridades','Pronosticos','Errores','Pruebas'):
    for dim,k in [('Rutas','Par'),('Grupos','Grupo'),('Meses','Mes')]:
        if k not in tablas[hecho]:continue
        assert set(tablas[hecho][k])<=set(tablas[dim][k]) and tablas[dim][k].is_unique
        modelo['relationships'].append({'name':clave(hecho+dim),'fromTable':hecho,'fromColumn':k,
            'toTable':dim,'toColumn':k,'crossFilteringBehavior':'oneDirection'})
ent='#,0'; pct='0.00%;-0.00%;0.00%'; dec='0.00'; measures={}
def medida(tab,name,dax,fmt=ent):
    obj={'name':name,'expression':dax,'lineageTag':clave('DAX/'+name)}
    if fmt: obj['formatString']=fmt
    M[tab].setdefault('measures',[]).append(obj)
    measures[name]=tab
medida('Trafico','Año activo','SELECTEDVALUE(Corte[Anio], 2025)','0')
medida('Trafico','Pasajeros','VAR y = [Año activo] RETURN CALCULATE(SUM(Trafico[Pax]), Trafico[Anio] = y)')
medida('Trafico','Año previo comparable','VAR y = [Año activo] VAR limite = IF(y = 2026, 11, 12) RETURN CALCULATE(SUM(Trafico[Pax]), Trafico[Anio] = y - 1, Trafico[Mes] <= limite)')
medida('Trafico','Variación anual','IF(NOT ISBLANK([Pasajeros]), DIVIDE([Pasajeros] - [Año previo comparable], [Año previo comparable]))',pct)
medida('Trafico','Pares activos','VAR y = [Año activo] RETURN CALCULATE(DISTINCTCOUNT(Trafico[Par]), Trafico[Anio] = y)')
medida('Trafico','Cuota de grupo','DIVIDE([Pasajeros], CALCULATE([Pasajeros], REMOVEFILTERS(Grupos)))',pct)
medida('Trafico','Concentración','VAR totalPax = CALCULATE([Pasajeros], REMOVEFILTERS(Grupos)) RETURN IF(totalPax > 0, CALCULATE(SUMX(VALUES(Grupos[Grupo]), POWER(DIVIDE([Pasajeros], totalPax), 2)), REMOVEFILTERS(Grupos)))','0.000')
medida('Trafico','Grupos activos','VAR y = [Año activo] RETURN CALCULATE(DISTINCTCOUNT(Trafico[Grupo]), Trafico[Anio] = y, REMOVEFILTERS(Grupos))')
medida('Trafico','Cuota sin Santiago','DIVIDE(CALCULATE([Pasajeros], KEEPFILTERS(Rutas[Red] = "Sin Santiago")), [Pasajeros])',pct)
medida('Trafico','Pares sin Santiago','CALCULATE([Pares activos], KEEPFILTERS(Rutas[Red] = "Sin Santiago"))')
medida('Operaciones','Despegues','SUM(Operaciones[Vuelos])')
medida('Operaciones','Pares operados','DISTINCTCOUNT(Operaciones[Par])')
medida('Operaciones','Familia A321','DIVIDE(CALCULATE([Despegues], KEEPFILTERS(Operaciones[Avion] IN {"A321","A21N"})), [Despegues])',pct)
for k in ['Latitud','Longitud']:
    medida('Operaciones',k+' destino','IF([Despegues] > 0, SELECTEDVALUE(Rutas['+k+']))','0.000000')
medida('Prioridades','Estrategia activa','SELECTEDVALUE(Escenarios[Escenario], "Equilibrado")',None)
for nombre,col,fmt in [('Puntos','Nota',dec),('Posición','Puesto',ent),('Avance anual','Crecimiento',pct),('Variación prevista','Proyeccion',pct),('Variabilidad interanual','Variabilidad',pct),('Error previo','Error',pct),('HHI móvil','HHI','0.000'),('Pax móviles','Volumen',ent)]:
    medida('Prioridades',nombre,'VAR s = [Estrategia activa] RETURN IF(HASONEVALUE(Rutas[Par]), CALCULATE(MAX(Prioridades['+col+']), Prioridades[Escenario] = s))',fmt)
medida('Prioridades','Candidatas','DISTINCTCOUNT(Prioridades[Par])')
medida('Prioridades','Mejor nota','MAXX(VALUES(Rutas[Par]), [Puntos])',dec)
medida('Prioridades','Prioridad máxima','VAR pares = FILTER(VALUES(Rutas[Ruta]), NOT ISBLANK([Posición])) RETURN CONCATENATEX(TOPN(1, pares, [Posición], ASC), Rutas[Ruta], "")',None)
medida('Pronosticos','Proyección','SUM(Pronosticos[Central])')
medida('Pronosticos','Pares previstos','DISTINCTCOUNT(Pronosticos[Par])')
medida('Pronosticos','Banda inferior','IF(HASONEVALUE(Rutas[Par]), SUM(Pronosticos[Baja]))')
medida('Pronosticos','Banda superior','IF(HASONEVALUE(Rutas[Par]), SUM(Pronosticos[Alta]))')
medida('Errores','WAPE','IF(HASONEVALUE(Errores[Algoritmo]), DIVIDE(SUM(Errores[Absoluto]), SUM(Errores[Real])))',pct)
medida('Errores','MAE','IF(HASONEVALUE(Errores[Algoritmo]), AVERAGE(Errores[Absoluto]))',dec)
medida('Errores','RMSE','IF(HASONEVALUE(Errores[Algoritmo]), SQRT(AVERAGE(Errores[Cuadrado])))',dec)
medida('Errores','WAPE SARIMA','CALCULATE([WAPE], Errores[Algoritmo] = "SARIMA")',pct)
medida('Errores','Pares de prueba','DISTINCTCOUNT(Errores[Par])')
medida('Pruebas','Selecciones','COUNTROWS(Pruebas)')
medida('Pruebas','Evaluables','COUNT(Pruebas[Acierto])')
medida('Pruebas','Aciertos','SUM(Pruebas[Acierto])')
medida('Pruebas','Aumentan','SUM(Pruebas[Positivo])')
medida('Pruebas','Tasa de aciertos','DIVIDE([Aciertos], [Evaluables])',pct)
for k in ('Equilibrado','Volumen'):
    medida('Pruebas','Tasa '+k,'CALCULATE([Tasa de aciertos], Pruebas[Regla] = "'+k+'")',pct)
medida('Pruebas','Ventaja en pp','IF(NOT ISBLANK([Tasa Equilibrado]) && NOT ISBLANK([Tasa Volumen]), 100 * ([Tasa Equilibrado] - [Tasa Volumen]))',dec)
medida('Pruebas','Cortes','DISTINCTCOUNT(Pruebas[Corte])')
guardar(B/'model.bim',{'name':'Aerometria','compatibilityLevel':1601,'model':modelo})
(P/'Medidas.dax').write_text('\n\n'.join('// '+tab['name']+'\n'+m['name']+' =\n    '+m['expression'] for tab in modelo['tables'] for m in tab.get('measures',[]))+'\n',encoding='utf-8')

BASE='https://developer.microsoft.com/json-schemas/fabric/'
def item(k):
    return BASE+'item/'+k+'/schema.json'
def schema(k):
    return item('report/definition/'+k)
guardar(P/'Aerometria.pbip',{'$schema':BASE+'pbip/pbipProperties/1.0.0/schema.json','version':'1.0','artifacts':[{'report':{'path':R.name}}],'settings':{'enableAutoRecovery':True}})
guardar(B/'definition.pbism',{'$schema':item('semanticModel/definitionProperties/1.0.0'),'version':'1.0','settings':{}})
guardar(R/'definition.pbir',{'$schema':item('report/definitionProperties/2.0.0'),'version':'4.0','datasetReference':{'byPath':{'path':'../'+B.name}}})
guardar(F/'version.json',{'$schema':schema('versionMetadata/1.0.0'),'version':'2.0.0'})
navy='#153552'; teal='#007C77'; orange='#BD502D'; muted='#506981'
guardar(R/'StaticResources/RegisteredResources/Aerometria.json',{'name':'Aerometria','dataColors':[teal,navy,orange,'#4678AB','#B58D36','#5CA9AD'],'background':'#FFFFFF','foreground':navy,'tableAccent':teal})
guardar(F/'report.json',{'$schema':schema('report/2.0.0'),'themeCollection':{
    'baseTheme':{'name':'CY24SU10','reportVersionAtImport':'5.59','type':'SharedResources'},
    'customTheme':{'name':'Aerometria.json','reportVersionAtImport':'5.59','type':'RegisteredResources'}},
    'resourcePackages':[{'name':'SharedResources','type':'SharedResources','items':[{'name':'CY24SU10','path':'BaseThemes/CY24SU10.json','type':'BaseTheme'}]},
    {'name':'RegisteredResources','type':'RegisteredResources','items':[{'name':'Aerometria.json','path':'Aerometria.json','type':'CustomTheme'}]}]})
def val(v):
    return {'expr':{'Literal':{'Value':str(v).lower() if isinstance(v,bool) else str(v)+'D' if isinstance(v,int) else "'"+v.replace("'","''")+"'"}}}
def color(v):return {'solid':{'color':val(v)}}
def props(**p):return [{'properties':p}]
paginas=[]
def pagina(titulo,nota):
    global folder,n
    n=0
    codigo=id20(titulo);paginas.append(codigo)
    folder=F/'pages'/codigo
    guardar(folder/'page.json',{'$schema':schema('page/2.0.0'),'name':codigo,'displayName':titulo,'displayOption':'FitToPage','width':1440,'height':880,'objects':{'background':props(color=color('#EDF3F6'),transparency=val(0))}})
    texto(20,12,1400,60,'AEROMETRÍA     /     '+titulo,21,navy)
    texto(20,823,1400,47,nota,12,muted)
def poner(v,x,y,w,h):
    global n
    n+=1
    nombre=id20(folder.name+str(n))
    guardar(folder/'visuals'/nombre/'visual.json',{'$schema':schema('visualContainer/2.1.0'),'name':nombre,'position':{'x':x,'y':y,'height':h,'width':w,'z':n,'tabOrder':n},'visual':v})
def texto(x,y,w,h,s,size,c):
    poner({'visualType':'textbox','objects':{'general':props(paragraphs=[{'textRuns':[{'value':s,'textStyle':{'fontFamily':'Segoe UI','fontSize':str(size)+'pt','fontWeight':'bold' if size>15 else 'normal','color':c}}]}])}},x,y,w,h)
def campo(f):
    if '.' in f:tab,name=f.split('.');tipo='Column'
    else:tab,name,tipo=measures[f],f,'Measure'
    return {tipo:{'Expression':{'SourceRef':{'Entity':tab}},'Property':name}}
def visual(tipo,title,box,roles,sort=None):
    query={'queryState':{}}
    for role,fs in roles.items():
        pro=[]
        for x in fs.split('|'):
            ref=x if '.' in x else measures[x]+'.'+x
            p={'field':campo(x),'queryRef':ref,'nativeQueryRef':ref.split('.')[1]}
            if role in ('Category','Rows','Columns'):p['active']=True
            pro.append(p)
        query['queryState'][role]={'projections':pro}
    if sort:query['sortDefinition']={'sort':[{'field':campo(sort.lstrip('-')),'direction':'Descending' if sort.startswith('-') else 'Ascending'}]}
    style={'title':props(show=val(True),text=val(title),fontColor=color(navy),fontSize=val(12),bold=val(True)),
           'background':props(show=val(True),color=color('#FFFFFF'),transparency=val(0))}
    v={'visualType':tipo,'query':query,'visualContainerObjects':style,'drillFilterOtherVisuals':True}
    if tipo=='slicer':v['objects']={'data':props(mode=val('Dropdown')),'header':props(show=val(False)),'selection':props(singleSelect=val(True))}
    if tipo=='card':v['objects']={'labels':props(fontSize=val(20),color=color(teal),labelDisplayUnits=val(1)),'categoryLabels':props(show=val(False))}
    poner(v,*box)
def filtros(*args):
    step=1400/len(args)
    for i,(k,tit) in enumerate(args):visual('slicer',tit,(20+i*step,76,step-10,86),{'Values':k})
def tarjetas(*args):
    step=1400/len(args)
    for i,(k,tit) in enumerate(args):visual('card',tit,(20+i*step,174,step-10,100),{'Values':k})
iz=(20,288,683,250);de=(717,288,693,250);ab=(20,552,1390,258)
def graf(tit,box,dim,metric,tipo='clusteredBarChart',sort=None,serie=None):
    args={'Category':dim,'Y':metric}
    if serie:args['Series']=serie
    visual(tipo,tit,box,args,sort)
def tabla_v(tit,box,fs,sort):visual('tableEx',tit,box,{'Values':fs},sort)
year=('Corte.Anio','Año · inicial 2025')
ruta=('Rutas.Ruta','Par de localidades')
red=('Rutas.Red','Red')
pagina('01   Mercado nacional','JAC Chile    /    Pasajeros de pago en ambos sentidos. En 2026 se compara enero–noviembre. El archivo comienza en 2017.')
filtros(year,red,('Grupos.Grupo','Grupo aéreo'))
tarjetas(('Pasajeros','Pasajeros de pago'),('Cuota sin Santiago','Cuota sin Santiago'),('Variación anual','Cambio interanual'),('Pares activos','Pares con tráfico'))
graf('Perfil mensual · mismo período anterior',iz,'Meses.Nombre','Pasajeros|Año previo comparable','lineChart','Meses.Nombre')
graf('Pasajeros por grupo',de,'Grupos.Grupo','Pasajeros',sort='-Pasajeros')
tabla_v('Mercados ordenados por volumen',ab,'Rutas.Ruta|Rutas.Par|Rutas.Red|Pasajeros|Año previo comparable|Variación anual','-Pasajeros')
pagina('02   Competencia','HHI de 0 a 1. Una cuota alta del líder eleva la concentración. Los pasajeros por par pueden incluir escalas sin cambio de avión.')
filtros(year,red,ruta)
tarjetas(('Año activo','Año de análisis'),('Pasajeros','Pasajeros'),('Grupos activos','Grupos con pasajeros'),('Concentración','HHI del mercado filtrado'))
graf('Cuota sobre el tráfico seleccionado',iz,'Grupos.Grupo','Cuota de grupo',sort='-Cuota de grupo')
graf('Pasajeros mensuales por grupo',de,'Meses.Nombre','Pasajeros','lineChart','Meses.Nombre','Grupos.Grupo')
tabla_v('Concentración y tamaño por ruta',ab,'Rutas.Ruta|Pasajeros|Grupos activos|Concentración|Variación anual','-Pasajeros')
pagina('03   Red de Concepción','Siete pares con CCP · ambos sentidos, 2023–2025. El mapa ubica el otro extremo. Un despegue corresponde a un tramo físico.')
filtros(('Operaciones.Ejercicio','Año de operación'),('Grupos.Grupo','Grupo aéreo'),('Operaciones.Avion','Aeronave'))
tarjetas(('Despegues','Despegues registrados'),('Pares operados','Pares con operaciones'),('Familia A321','Cuota de A321 y A21N'))
visual('map','Extremos de las conexiones con CCP',(20,288,476,522),{'Category':'Rutas.Destino','Latitude':'Latitud destino','Longitude':'Longitud destino','Size':'Despegues'})
graf('Despegues por par',(510,288,900,250),'Rutas.Ruta','Despegues',sort='-Despegues')
graf('Evolución anual por grupo',(510,552,900,258),'Operaciones.Ejercicio','Despegues','clusteredColumnChart','Operaciones.Ejercicio','Grupos.Grupo')
pagina('04   Prioridades comerciales','Corte noviembre de 2026 · puestos nacionales fijos por escenario. El puntaje prioriza estudios comerciales y no estima rentabilidad.')
filtros(('Escenarios.Escenario','Escenario · inicial Equilibrado'),red)
tarjetas(('Estrategia activa','Escenario activo'),('Candidatas','Rutas elegibles'),('Prioridad máxima','Mejor puesto visible'),('Mejor nota','Mayor puntaje sobre 100'))
graf('Puntaje por ruta',(20,288,485,522),'Rutas.Ruta','Puntos',sort='-Puntos')
tabla_v('Criterios · tasas sobre períodos comparables',(520,288,890,522),'Posición|Rutas.Ruta|Pax móviles|Avance anual|HHI móvil|Variación prevista|Variabilidad interanual|Error previo','Posición')
pagina('05   Predicción de pasajeros','Prueba histórica y proyección tienen universos distintos. Selecciona una ruta para ver su banda empírica. Las proyecciones no son cifras oficiales.')
filtros(red,ruta)
tarjetas(('Pares de prueba','Pares evaluados'),('WAPE SARIMA','WAPE SARIMA'),('Pares previstos','Pares proyectados'),('Proyección','Pasajeros proyectados'))
graf('Error WAPE · junio a noviembre de 2026',iz,'Errores.Algoritmo','WAPE',sort='WAPE')
graf('Proyección · diciembre 2026 a mayo 2027',de,'Pronosticos.Periodo','Proyección|Banda inferior|Banda superior','lineChart','Pronosticos.Periodo')
tabla_v('Prueba a seis meses · menor error es mejor',ab,'Errores.Algoritmo|WAPE|MAE|RMSE','WAPE')
pagina('06   Evaluación histórica','Acierto = superar la variación nacional en el semestre siguiente. Crecimiento tiene una elección incompleta. Las selecciones se repiten entre cortes.')
filtros(('Pruebas.Corte','Último mes de información · todos los cortes al inicio'),red)
tarjetas(('Cortes','Cortes semestrales'),('Tasa Equilibrado','Equilibrado'),('Tasa Volumen','Solo volumen'),('Ventaja en pp','Diferencia en puntos porcentuales'))
graf('Tasa sobre selecciones evaluables',iz,'Pruebas.Regla','Tasa de aciertos',sort='-Tasa de aciertos')
graf('Aciertos por corte y estrategia',de,'Pruebas.Corte','Aciertos','lineChart','Pruebas.Corte','Pruebas.Regla')
tabla_v('Comparación de seis estrategias',ab,'Pruebas.Regla|Selecciones|Evaluables|Aciertos|Tasa de aciertos|Aumentan','-Tasa de aciertos')
guardar(F/'pages/pages.json',{'$schema':schema('pagesMetadata/1.0.0'),'pageOrder':paginas,'activePageName':paginas[0]})
print(len(measures),'medidas,',len(modelo['relationships']),'relaciones')
plantilla=P/'vista.html.in'
if plantilla.exists():
    payload={k:[list(v.columns),json.loads(v.to_json(orient='values',double_precision=12))] for k,v in tablas.items()}
    (P/'Aerometria.html').write_text(plantilla.read_text().replace('/*DATOS*/',json.dumps(payload,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')),encoding='utf-8')
