"""Staging importer: official decisive rounds for the Chile governor comparison."""
from pathlib import Path
import openpyxl, hashlib, json, re

DIGEST = '81cf613af178c51ed0b06a03de455327f7da7dd49a34344bb70f3ba4b45c6fe5'
PDF = 'https://tribunalcalificador.cl/wp-content/uploads/2024/11/817-2024-calificaciongore1.pdf'
REGIONS = {1:'Tarapacá',2:'Antofagasta',3:'Atacama',4:'Coquimbo',5:'Valparaíso',
           6:'O’Higgins',7:'Maule',8:'Biobío',9:'La Araucanía',10:'Los Lagos',11:'Aysén',
           12:'Magallanes',13:'Santiago Metropolitan',14:'Los Ríos',15:'Arica y Parinacota',16:'Ñuble'}
manifest=dict(line.strip().split(' ',1) for line in Path(__file__).with_name('chile-governor-workbooks.txt').read_text().splitlines())
ids21=(1,2,3,4,6,7,8,9,10,13,14,15,16)
ids24=(15,2,3,4,5,13,6,7,8,9,10)
results={}

def pin(key):
    filename=Path(key+'.xlsx')
    return {'url':manifest[key],'sha256':hashlib.sha256(filename.read_bytes()).hexdigest()}

def save(year, region, round_no, candidate, valid, null, blank, cast, registered, source):
    assert sum(c['votes'] for c in candidate)==valid and valid+null+blank==cast
    assert all(c['votes']>=0 for c in candidate)
    assert registered is None or cast<=registered
    assert len(candidate)==2 if round_no==2 else len(candidate)>2
    k=f'{year}-{region}'
    assert k not in results
    results[k]={'year':year,'regionCode':region,'region':REGIONS[region],'round':round_no,
                'candidates':sorted(candidate,key=lambda c:-c['votes']),'valid':valid,'null':null,
                'blank':blank,'cast':cast,'registered':registered,'source':source}

for index, region in enumerate(ids21,1):
    key=f'21-2-{index:02}'
    wb=openpyxl.load_workbook(key+'.xlsx',read_only=True,data_only=True)
    rows=list(wb.worksheets[0].iter_rows(max_col=12, values_only=True))
    country_rows=list(wb.worksheets[1].iter_rows(min_row=2,max_row=2,values_only=True))
    assert country_rows[0][0] == region,(key,country_rows[0])
    cand=[]; nums={}; pact=None; winner=None
    for row in rows:
        col=1 if region==15 else 3
        label, votes, status=row[col:col+3]
        if not isinstance(label,str): continue
        if re.match(r'^\d+\.',label) and type(votes)==int:
            cand.append({'name':label.split('.',1)[1].strip().title(),'votes':votes,'pact':pact})
            if status=='ELECTO': winner=cand[-1]
        elif label.strip() == 'CANDIDATURA INDEPENDIENTE':
            pact = 'Independent'
        elif re.match(r'^[A-Z]{1,3}\.',label):pact=label.split('.',1)[1].strip().title()
        elif type(votes)==int:nums[label.strip().lower()]=votes
    assert winner is not None and winner['votes']==max(c['votes'] for c in cand),(key,cand,nums)
    save(2021,region,2,cand,sum(c['votes'] for c in cand),nums['nulos'],nums['blancos'],nums['votos emitidos'],nums['inscritos'],pin(key))

for index, region in [(6,5),(16,11),(17,12)]:
    key=f'21-1-{index:02}'; wb=openpyxl.load_workbook(key+'.xlsx',read_only=True,data_only=True)
    rows=list(wb.worksheets[0].iter_rows(max_col=12, values_only=True))
    assert any('NO ES NECESARIA UNA SEGUNDA VUELTA' in str(c) for r in rows for c in r)
    items=[{'name':r[2].title(),'pact':r[5].title(),'votes':r[7]} for r in rows
           if type(r[1])==int and isinstance(r[2],str) and type(r[7])==int]
    nums={r[2].lower():r[3] for r in rows if r[2] in ('Votos NULOS','Votos BLANCO')}
    totals={r[5].lower():r[7] for r in rows if r[5] in ('TOTAL VOTOS','VOTOS VÁLIDAMENTE EMITIDOS')}
    save(2021,region,1,items,totals['votos válidamente emitidos'],nums['votos nulos'],nums['votos blanco'],totals['total votos'],None,pin(key))

for index,region in enumerate(ids24,1):
    key=f'24-2-{index:02}'
    wb=openpyxl.load_workbook(key+'.xlsx',read_only=True,data_only=True)
    assert int(wb.worksheets[0].title.split('.')[0])==region
    cand=[]; nums={}
    for row in wb.worksheets[0].iter_rows(max_col=12, values_only=True):
        code,label,votes=row[2:5]
        if isinstance(label,str) and type(votes)==int and re.match(r'^\d+\.',str(code)):
            name,pact=label.strip().rsplit(' (',1)
            cand.append({'name':name.strip().title(),'pact':pact.rstrip(')').title(),'votes':votes})
        elif type(votes)==int and isinstance(label,str): nums[label.strip().lower()]=votes
    save(2024,region,2,cand,nums['votación válidamente emitida'],nums['nulos'],nums['blancos'],
         nums['total votación'],nums['inscritos'],pin(key))

assert hashlib.sha256(Path('24-r1.pdf').read_bytes()).hexdigest()==DIGEST
# Transcribed only the five contests decided in round one, from the signed judgment.
first24={
1:(5,175702,19151,13898,208751,262667,[
 ('Marco Antonio Quevedo Villegas',10309),('Cristian Cabezas Mundaca',13836),('José Miguel Carvajal Gallardo',81293),
 ('Patricio Andrés Quisbert Lazo',15693),('Jorge Osvaldo Muñoz Oyarce',36100),('Natán Olivos Núñez',18471)]),
16:(10,330605,35569,32611,398785,446936,[
 ('Erick Jiménez Garay',21293),('Cristian Salem Quilodrán Parra',18056),('Óscar Crisóstomo Llanos',136383),
 ('Juan Manuel Rivas Garrido',19404),('Jorge Luis Sánchez Fuentealba',44178),('Benjamín Maureira Álvarez',44231),
 ('Ignacio Marín Abuin',47060)]),
14:(12,259839,25817,20566,306222,366458,[
 ('Tamar Angélica Muñoz Sepúlveda',19054),('Luis Cuvertino Gómez',106265),('Carolina Andrea Zúñiga Brito',49445),('Omar Sabat Guzmán',85075)]),
11:(13,62257,5044,4860,72161,99049,[
 ('Liset Noelia Quilodrán Quíñinao',2912),('Andrea Macías Palma',20872),('Marcelo Santana Vargas',33822),('Jorge Patricio Abello Moll',4651)]),
12:(13,95893,13594,10080,119567,158565,[
 ('Ramón Segundo Vargas Guerrero',6084),('Jorge Mauricio Flies Añón',39170),('Alejandro Gabriel Riquelme Ducci',22551),
 ('Daniela Arecheta Bórquez',19314),('José Raúl Barría Bustamante',8774)]),
}
for region,(page,valid,null,blank,cast,registered,candidates) in first24.items():
    save(2024,region,1,[{'name':n,'votes':v,'pact':None} for n,v in candidates],valid,null,blank,cast,registered,
         {'url':f'{PDF}#page={page}','sha256':DIGEST})

assert {k for k in results}=={f'{y}-{r}' for y in (2021,2024) for r in REGIONS}
print('{"office":"regional governor","scope":"decisive rounds only","contests":[\n' +
      ',\n'.join(json.dumps(row, ensure_ascii=False, separators=(',', ':')) for row in results.values()) + '\n]}')
