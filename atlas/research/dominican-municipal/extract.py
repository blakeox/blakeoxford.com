"""Extract printed JCE council seat allocations from pdftotext -layout input."""
import json
import re
from pathlib import Path
n=r'[\d,]+'
row=re.compile(r'^\s*(\d{2})\s+(.+?)\s{2,}('+n+r')((?:\s+'+n+r')*)\s+(\d+|-{2,})\s*$')
for id in (16970,29915):
 out=[]
 for pageno,p in enumerate(Path(f'{id}.txt').read_text().split('\f'),1):
  if not p.strip():continue
  office='regidor' if re.search(r'^\s*REGIDORES\s*$',p,re.M) else 'vocal' if re.search(r'^\s*VOCALES\s*$',p,re.M) else None
  assert office,(id,pageno)
  header=next(l for l in p.splitlines() if 'Votos' in l and 'Total' in l and re.search(r'\b1\b',l))
  expected=int(re.findall(r'\d+',header)[-1])
  entries=[]
  for l in p.splitlines()[p.splitlines().index(header)+1:]:
   if not l.strip():continue
   m=row.fullmatch(l)
   if not m: raise ValueError(f'Unparsed seat row in {id}, page {pageno}: {l!r}')
   code,label,v,mid,seats=m.groups()
   nums=list(map(lambda x:int(x.replace(',','')),mid.split()))
   votes=int(v.replace(',',''))
   assert nums[0]==votes,(id,pageno,l)
   entries.append(dict(ballotCode=code,label=label,votes=votes,seats=int(seats) if seats.isdigit() else 0))
  if sum(x['seats'] for x in entries) != expected:
   raise ValueError(f'Seat discrepancy in {id}, page {pageno}')
  out.append(dict(source=id,page=pageno,office=office,expected=expected,header=[l.strip() for l in p.splitlines() if re.search(r'Provincia\s*:|Municipio\s*:|Circunscripci[oó]n\s*:',l)],entries=entries))
 for office, contests, quota in (('regidor', 164, 1164), ('vocal', 235, 735)):
  contests_for_office = [record for record in out if record['office'] == office]
  if len(contests_for_office) != contests or sum(record['expected'] for record in contests_for_office) != quota:
   raise ValueError(f'Unexpected coverage in {id} for {office}')
 Path(f'seats-{id}.json').write_text(json.dumps(out,ensure_ascii=False,separators=(',',':'))+'\n')

