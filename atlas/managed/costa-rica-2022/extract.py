"""Extract official 2022 workbook in read-only mode; pass its local .xlsm path."""
import json, openpyxl, re, sys
from pathlib import Path
w=openpyxl.load_workbook(sys.argv[1],read_only=True,data_only=True,keep_links=False)
parties=[' '.join(str(v).split()) for v in list(w['C1.2'].values)[5][6:31]]
def num(v):
 assert type(v) in (int,float) and abs(v-round(v))<.00001 and v>=0,v
 return round(v)
def fields(row):
 v=list(row); obj={'boards':num(v[1]),'electors':num(v[2]),'cast':num(v[3]),'valid':num(v[5]),'votes':[num(x) for x in v[6:31]],'invalid':num(v[31]),'blank':num(v[32])}
 assert sum(obj['votes'])==obj['valid'],(v[0],obj)
 return obj
provinces=[]
for sheet in range(3,10):
 rows=list(w[f'C1.{sheet}'].values)
 idx=next(i for i,r in enumerate(rows) if isinstance(r[0],str) and r[0].startswith('PROVINCIA '))
 prov={'name':rows[idx][0].removeprefix('PROVINCIA '),**fields(rows[idx]),'cantons':[]}
 for row in rows[idx+1:]:
  label=row[0]
  if not isinstance(label,str) or not isinstance(row[1],(int,float)):continue
  m=re.fullmatch(r'CANTÓN\s+(\d+)\s+(.+)',label)
  if m:
   canton={'number':int(m.group(1)),'name':re.sub(r'\s*1/$', '', m.group(2)),**fields(row),'districts':[]};prov['cantons'].append(canton)
  else: canton['districts'].append({'name':label,**fields(row)})
 provinces.append(prov)
print([(p['name'],len(p['cantons']),sum(len(c['districts']) for c in p['cantons'])) for p in provinces])
# Matambú district is absent from C1.7; C1.15 reports it explicitly.
matambu=next(r for r in w['C1.15'].values if r[0]=='DISTRITO: MATAMBÚ')
assert provinces[4]['cantons'][-1]['name']=='HOJANCHA'
provinces[4]['cantons'][-1]['districts'].append({'name':'MATAMBÚ',**fields(matambu)})
# The detailed sheet retains 240 excess blanks in two summaries. C1.2 has
# the documented correction; district rows are individually consistent.
assert provinces[0]['blank'] - 240 == 2799
assert provinces[0]['cantons'][2]['name'] == 'DESAMPARADOS' and provinces[0]['cantons'][2]['blank'] == 645
provinces[0]['blank'] -= 240
provinces[0]['cantons'][2]['blank'] -= 240
for p in provinces:
 for row in [p] + [x for c in p['cantons'] for x in [c]+c['districts']]:
  assert row['valid'] + row['invalid'] + row['blank'] == row['cast'], row['name']

keys=('boards','electors','cast','valid','invalid','blank')
def reconcile(parent,children):
 for k in keys:
  assert sum(c[k] for c in children)==parent[k],(parent['name'],k,sum(c[k] for c in children),parent[k])
 for i in range(25): assert sum(c['votes'][i] for c in children)==parent['votes'][i],(parent['name'],parties[i])
for p in provinces:
 for c in p['cantons']:reconcile(c,c['districts'])
 reconcile(p,p['cantons'])
rows=list(w['C1.2'].values);national=fields(rows[6]);abroad=fields(next(r for r in rows if r[0]=='EXTRANJERO'))
# C1.2 is an independent canton table with the blank-ballot correction.
source_rows = [r for r in rows[7:] if isinstance(r[0], str) and isinstance(r[1], (int, float)) and not r[0].startswith('PROVINCIA ') and r[0] != 'EXTRANJERO']
cantons = [c for p in provinces for c in p['cantons']]
assert len(source_rows) == len(cantons) == 82
for row, canton in zip(source_rows, cantons, strict=True):
 row = list(row)
 # C1.2 leaves Movimiento Libertario blank for San Mateo; C1.4 reports zero.
 if canton['name'] == 'SAN MATEO':
  assert row[18] is None and canton['votes'][12] == 0
  row[18] = 0
 assert row[0] == canton['name'] and fields(row) == {k: canton[k] for k in (*keys, 'votes')}, (row[0], canton['name'], fields(row), {k: canton[k] for k in (*keys, 'votes')})

for k in keys: assert sum(p[k] for p in provinces)+abroad[k]==national[k],k
for i in range(25):assert sum(p['votes'][i] for p in provinces)+abroad['votes'][i]==national['votes'][i],parties[i]
print('national',national)
d={'country':'CRI','date':'2022-02-06','workbook':'https://www.tse.go.cr/zip/elecciones/computovotos_febrero_abril_2022.zip','report':'https://www.tse.go.cr/pdf/elecciones/computovotos_febrero_abril_2022.pdf','parties':parties,'national':national,'provinces':provinces,'abroad':abroad}
(Path(__file__).parent / 'presidential.json').write_text(json.dumps(d,ensure_ascii=False,separators=(',',':'))+'\n', encoding='utf-8')
