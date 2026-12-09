"""Extract the official 2026 workbook; pass its local .xlsm path as the sole argument.

Uses openpyxl in read-only, data-only mode; never executes workbook macros.
"""
import json, openpyxl, re, sys
from pathlib import Path
w=openpyxl.load_workbook(sys.argv[1],read_only=True,data_only=True,keep_links=False)
FIELDS = ('boards', 'electors', 'cast', 'valid', 'invalid', 'blank')
parties=[' '.join(str(v).split()) for v in list(w['C1.2'].values)[5][6:26]]
def fields(row):
    v=list(row)
    assert all(type(x) is int and x>=0 for x in [v[1],v[2],v[3],v[5],*v[6:28]]),str(v[:30])
    obj={'boards':v[1],'electors':v[2],'cast':v[3],'valid':v[5],'votes':v[6:26],'invalid':v[26],'blank':v[27]}
    assert sum(obj['votes'])==obj['valid'] and obj['valid']+obj['invalid']+obj['blank']==obj['cast'],str(v[:30])
    return obj
def parse(label,kind):
 m=re.fullmatch(kind+r'\s+(\d+)\s+(.+)',label)
 assert m,(kind,label)
 return int(m.group(1)),m.group(2)
provinces=[]
for sheet in range(3,10):
 rows=list(w[f'C1.{sheet+8}'].values)
 name=rows[7][0].removeprefix('PROVINCIA ')
 prov={'name':name,**fields(rows[7]),'cantons':[]}
 for row in rows[8:]:
  label=row[0]
  if not isinstance(label,str): continue
  if label.startswith('CANTÓN'):
   no,name=parse(label,'CANTÓN'); canton={'number':no,'name':name,**fields(row),'districts':[]};prov['cantons'].append(canton)
  elif label.startswith('DISTRITO'):
   no,name=parse(label,'DISTRITO'); canton['districts'].append({'number':no,'name':name,**fields(row)})
 provinces.append(prov)
print('provinces',[(p['name'],len(p['cantons']),sum(len(c['districts']) for c in p['cantons'])) for p in provinces])
for p in provinces:
 for c in p['cantons']:
  for k in ['boards','electors','cast','valid','invalid','blank']:
   assert sum(d[k] for d in c['districts'])==c[k],(p['name'],c['name'],k,sum(d[k] for d in c['districts']),c[k])
  assert [sum(d['votes'][i] for d in c['districts']) for i in range(20)]==c['votes'],(p['name'],c['name'])
 for k in ['boards','electors','cast','valid','invalid','blank']:
  assert sum(c[k] for c in p['cantons'])==p[k],(p['name'],k)
 assert [sum(c['votes'][i] for c in p['cantons']) for i in range(20)]==p['votes']
rows=list(w['C1.2'].values);national=fields(rows[7]);abroad=fields(next(r for r in rows if r[0]=='EXTRANJERO'))
source_cantons = [r for r in rows if isinstance(r[0], str) and re.match(r'^CANTÓN\s+\d+\s', r[0])]
assert len(source_cantons) == 84
for source, canton in zip(source_cantons, [c for p in provinces for c in p['cantons']], strict=True):
    assert parse(source[0], 'CANTÓN') == (canton['number'], canton['name'])
    assert fields(source) == {k: canton[k] for k in (*FIELDS, 'votes')}

for k in ['boards','electors','cast','valid','invalid','blank']:
 assert sum(p[k] for p in provinces)+abroad[k]==national[k],k
assert [sum(p['votes'][i] for p in provinces)+abroad['votes'][i] for i in range(20)]==national['votes']
assert (national['valid'],national['cast'],national['invalid'],national['blank'])==(2561343,2583185,12824,9018)
out={'country':'CRI','date':'2026-02-01','declaration':'https://www.tse.go.cr/juris/relevantes/1876-E11-2026.html','workbook':'https://www.tse.go.cr/zip/elecciones/computovotos_febrero2026.zip','parties':parties,'national':national,'provinces':provinces,'abroad':abroad}
(Path(__file__).parent / 'presidential-2026.json').write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n', encoding='utf-8')
