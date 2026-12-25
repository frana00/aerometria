"""Auditoría de la descarga JAC. Ejecutar desde la carpeta del proyecto."""
from pathlib import Path
import pandas as pd
import duckdb

base = Path("fuentes")
hist, mensual = [pd.read_csv(base / f, sep=";", low_memory=False)
                 for f in ["trafico_historico.csv", "trafico.csv"]]
for d in (hist, mensual):
    print(len(d), "filas", (100*d.Año+d.Mes).agg(['min','max']).tolist())
    print("nulos",d[['Año','Mes','Grupo','ORIG_1','DEST_1','PASAJEROS']].isna().sum().to_dict())
    print("meses",d.groupby('Año').Mes.nunique().value_counts().to_dict())
def comparar(d):
    return d.query("2022<=Año<=2025 and NAC=='NACIONAL'").groupby(
        ['Año','Mes','Grupo','ORIG_1','DEST_1']).PASAJEROS.sum()
a,b=comparar(hist).align(comparar(mensual))
print("celdas en solapamiento",len(a),"distintas",a.ne(b).sum(),"diferencia absoluta",a.sub(b,fill_value=0).abs().sum())
d=pd.concat([hist[hist.Año<2022],mensual],ignore_index=True)
print("dic 2025 todos",d.query("Año==2025 and Mes==12").PASAJEROS.sum())
d=d.query("NAC=='NACIONAL' and PASAJEROS>0").copy()
d['ruta']=['-'.join(sorted(par)) for par in zip(d.ORIG_1,d.DEST_1)]
d['periodo']=100*d.Año+d.Mes
print("rutas con mismo código",d[d.ORIG_1==d.DEST_1].ruta.unique())
print(d.groupby('Año').PASAJEROS.sum().tail(8))
y=d.query('Año==2025')
print(y.groupby('Grupo').PASAJEROS.sum())
r=y.groupby('ruta').agg(pax=('PASAJEROS','sum'),meses=('Mes','nunique'),grupos=('Grupo','nunique'))
print(r.groupby(['meses','grupos']).size())
print(r.sort_values('pax',ascending=False).head())
print(r[~r.index.str.contains('SCL')].sort_values('pax',ascending=False).head())
print("rutas",len(r),"12 meses",sum(r.meses==12),"sin SCL",sum(~r.index.str.contains('SCL')))
print("un grupo anual",r.query('grupos==1 and meses==12').sort_values('pax',ascending=False).head())
print("enero-noviembre",d.query('Año>=2025 and Mes<=11').groupby('Año').PASAJEROS.sum())
panel=d.pivot_table(index='ruta',columns='periodo',values='PASAJEROS',aggfunc='sum')
for year in [2024,2025,2026]:
    train=panel.loc[:,(year-2)*100+1:(year-1)*100+12].dropna()
    n=11 if year==2026 else 12
    actual=panel.loc[train.index,year*100+1:year*100+n]
    complete=actual.dropna()
    pred=train.loc[complete.index,(year-1)*100+1:(year-1)*100+n].to_numpy()
    print(year,"24 meses previos",len(train),"continuas en prueba",len(complete),
          "WAPE estacional",abs(complete.to_numpy()-pred).sum()/complete.to_numpy().sum())
k=pd.read_csv(base/'kpi_oferta_demanda.csv')
print('KPI',len(k),k.month_id.min(),k.month_id.max())
duckdb.sql("SET TimeZone='UTC'")
print(duckdb.sql("""select tipo_operacion,count(*),min(dt_operacion),max(dt_operacion)
from 'fuentes/vuelos.parquet' group by 1""").fetchall())

# Prueba exploratoria, no atribuye rentabilidad ni simula información en tiempo real.
def cuotas(tabla):
    grupos=tabla.groupby(['ruta','Grupo']).PASAJEROS.sum().unstack(fill_value=0)
    return grupos.div(grupos.sum(axis=1),axis=0)
print(cuotas(y).loc[['CJC-SCL','CCP-CJC','ANF-CCP']])
for year in (2024,2025):
    t=d[d.Año==year-1]
    q=cuotas(t)
    hhi=q.pow(2).sum(axis=1)
    candidatas=panel.loc[:,(year-2)*100+1:(year-1)*100+12].dropna().index
    prev=t.groupby('ruta').PASAJEROS.sum().loc[candidatas]
    futuro=d[d.Año==year].groupby('ruta').PASAJEROS.sum().reindex(candidatas)
    mercado=d[d.Año==year].PASAJEROS.sum()/t.PASAJEROS.sum()-1
    for nombre,score in [('volumen',prev),('volumen y HHI',prev.rank(pct=True)+hhi.loc[candidatas].rank(pct=True))]:
        top=score.nlargest(10).index
        print(year,nombre,top.tolist(), 'superan mercado',sum((futuro[top]/prev[top]-1)>mercado),'sin registros anuales',futuro[top].isna().sum(),'mercado',mercado)
