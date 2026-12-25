"""Controles de la instantánea y del informe. Ejecutar con Python 3 sin -O."""
import base64
import csv
import gzip
import io
import json
import re
from itertools import combinations
from pathlib import Path

root = Path(__file__).resolve().parent
model = json.loads((root/'Aerometria.SemanticModel/model.bim').read_text())['model']
rows, fields = {}, set()
for table in model['tables']:
    name = table['name']
    expression = '\n'.join(table['partitions'][0]['source']['expression'])
    assert '/Users/' not in expression and 'File.Contents' not in expression
    chunks = re.findall(r'^ *"([a-zA-Z0-9+/=]+)",?$', expression, re.M)
    data = gzip.decompress(base64.b64decode(''.join(chunks), validate=True))
    rows[name] = list(csv.DictReader(io.StringIO(data.decode())))
    assert list(rows[name][0]) == [c['name'] for c in table['columns']]
    for kind in ['Column', 'Measure']:
        fields.update((kind,name,c['name']) for c in table.get(kind.lower()+'s', []))

for rel in model['relationships']:
    keys = [r[rel['toColumn']] for r in rows[rel['toTable']]]
    assert len(set(keys)) == len(keys) and '' not in keys
    assert {r[rel['fromColumn']] for r in rows[rel['fromTable']]} <= set(keys)

pages = root/'Aerometria.Report/definition/pages'
order = json.loads((pages/'pages.json').read_text())['pageOrder']
assert len(order) == 6
count = 0
for page in order:
    boxes = []
    meta = json.loads((pages/page/'page.json').read_text())
    for file in (pages/page).glob('visuals/*/visual.json'):
        visual = json.loads(file.read_text())
        count += 1
        pos = visual['position']
        x, y = pos['x'], pos['y']
        box = x,y,x+pos['width'],y+pos['height']
        assert min(x,y)>=0 and box[2]<=meta['width'] and box[3]<=meta['height'], box
        boxes.append(box)
        query = visual['visual'].get('query', {})
        projections = [p for role in query.get('queryState',{}).values() for p in role['projections']]
        for p in projections + query.get('sortDefinition',{}).get('sort',[]):
            (kind, field), = p['field'].items()
            assert (kind,field['Expression']['SourceRef']['Entity'],field['Property']) in fields, file
    assert boxes
    for a,b in combinations(boxes,2):
        assert a[2]<=b[0] or b[2]<=a[0] or a[3]<=b[1] or b[3]<=a[1], (a,b)

def pax(year, end=12):
    return sum(int(r['Pax']) for r in rows['Trafico'] if r['Anio']==str(year) and int(r['Mes'])<=end)

assert (pax(2025),pax(2025,11),pax(2026)) == (16108293,14690164,14347772)
assert sum(int(r['Vuelos']) for r in rows['Operaciones']) == 42700
errors = [r for r in rows['Errores'] if r['Algoritmo']=='SARIMA']
assert round(100*sum(float(r['Absoluto']) for r in errors)/sum(float(r['Real']) for r in errors),2)==6.29
for rule,expected in [('Equilibrado',(41,55)),('Volumen',(31,55)),('Crecimiento',(33,54))]:
    hits = [int(r['Acierto']) for r in rows['Pruebas'] if r['Regla']==rule and r['Acierto']!='']
    assert (sum(hits),len(hits)) == expected, rule
print(len(rows),'tablas,',len(model['relationships']),'relaciones,',count,'objetos. Controles correctos.')
