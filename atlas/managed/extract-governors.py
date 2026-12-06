"""Build the governor election archive from TSE municipality-zone archives."""
import argparse, csv, hashlib, io, json, zipfile
from collections import defaultdict
from pathlib import Path

UF = dict(AC="Acre", AL="Alagoas", AP="Amapá", AM="Amazonas", BA="Bahia", CE="Ceará",
          DF="Federal District", ES="Espírito Santo", GO="Goiás", MA="Maranhão",
          MT="Mato Grosso", MS="Mato Grosso do Sul", MG="Minas Gerais", PA="Pará",
          PB="Paraíba", PR="Paraná", PE="Pernambuco", PI="Piauí", RJ="Rio de Janeiro",
          RN="Rio Grande do Norte", RS="Rio Grande do Sul", RO="Rondônia", RR="Roraima",
          SC="Santa Catarina", SP="São Paulo", SE="Sergipe", TO="Tocantins")
ARCHIVE = "https://cdn.tse.jus.br/estatistica/sead/odsele"
VALID_WIN = {"ELEITO"}
CYCLES = {2018: ("07/10/2018", "28/10/2018", 41), 2022: ("02/10/2022", "30/10/2022", 39)}
NUMFIELDS = {"eligible":"QT_APTOS", "cast":"QT_COMPARECIMENTO", "valid":"QT_TOTAL_VOTOS_VALIDOS",
             "blank":"QT_VOTOS_BRANCOS", "null":"QT_TOTAL_VOTOS_NULOS"}
FILES = {"candidate":"votacao_candidato_munzona","totals":"detalhe_votacao_munzona"}

def only_regular(row, uf, year):
    return (row["SG_UF"] == uf and row["CD_CARGO"] == "3" and row["CD_TIPO_ELEICAO"] == "2" and row["ANO_ELEICAO"] == str(year)
            and row["DT_ELEICAO"] in CYCLES[year][:2]
            and row["NR_TURNO"] in ("1","2"))

def rows(zipf, stem, uf, year):
    filename=f"{stem}_{year}_{uf}.csv"
    with zipf.open(filename) as file, io.TextIOWrapper(file,encoding="latin-1",newline="") as text:
        for row in csv.DictReader(text,delimiter=";"):
            if only_regular(row,uf,year):
                yield row

def sha(path):
    with open(path,"rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def main(folder, year=2022):
    first, runoff, round_count = CYCLES[year]
    iso = lambda day: "-".join(reversed(day.split("/")))
    sources={kind: {"url":f"{ARCHIVE}/{stem}/{stem}_{year}.zip",
                    "sha256":sha(folder / f"{stem}.zip")} for kind,stem in FILES.items()}
    out={"country":"BRA","office":"governor","year":year,"firstRoundDate":iso(first),
         "runoffDate":iso(runoff),"sourcePage":f"https://dadosabertos.tse.jus.br/dataset/resultados-{year}",
         "sources":sources,"states":[]}
    with zipfile.ZipFile(folder / f'{FILES["candidate"]}.zip') as votes, zipfile.ZipFile(folder / f'{FILES["totals"]}.zip') as totals:
        for uf,name in sorted(UF.items(),key=lambda x:x[1]):
            candidate=defaultdict(dict)
            detail=defaultdict(lambda: defaultdict(int))
            zone_keys=set()
            vote_keys=set()
            for r in rows(votes,FILES["candidate"],uf,year):
                nr=int(r["NR_TURNO"])
                key=r["SQ_CANDIDATO"]
                distinct=(nr,key,r["CD_MUNICIPIO"],r["NR_ZONA"],r.get("ST_VOTO_EM_TRANSITO"))
                assert distinct not in vote_keys,(uf,distinct)
                vote_keys.add(distinct)
                attributes={"number":int(r["NR_CANDIDATO"]),"name":r["NM_URNA_CANDIDATO"],
                            "party":r["SG_PARTIDO"],"result":r["DS_SIT_TOT_TURNO"]}
                c=candidate[nr].setdefault(key,attributes | {"votes":0,"nominalVotes":0})
                assert all(c[k]==v for k,v in attributes.items()),(uf,key,attributes,c)
                c["votes"]+=int(r["QT_VOTOS_NOMINAIS_VALIDOS"])
                c["nominalVotes"]+=int(r["QT_VOTOS_NOMINAIS"])
            for r in rows(totals,FILES["totals"],uf,year):
                nr=int(r["NR_TURNO"])
                key=(nr,r["CD_MUNICIPIO"],r["NR_ZONA"],r.get("ST_VOTO_EM_TRANSITO"))
                assert key not in zone_keys,(uf,key)
                zone_keys.add(key)
                for k,col in NUMFIELDS.items():
                    detail[nr][k]+=int(r[col])
                for col in ("QT_VOTOS_ANULADOS_APU_SEP","QT_TOTAL_VOTOS_ANUL_SUBJUD","QT_TOTAL_VOTOS_ANULADOS","QT_VOTOS_NULOS_TECNICOS","QT_VOTOS","QT_ABSTENCOES","QT_ELEITORES_SECOES_NAO_INSTALADAS"):
                    if col in r:
                        detail[nr][col]+=int(r[col])
            assert candidate.keys()==detail.keys() and 1 in candidate
            rounds=[]
            for nr,data in sorted(candidate.items()):
                candidates=sorted(data.values(),key=lambda c:(-c["votes"],c["number"]))
                facts=dict(detail[nr])
                assert sum(c["votes"] for c in candidates)==facts["valid"],(uf,nr,facts,sum(c["votes"] for c in candidates))
                residual=facts["cast"]-sum(facts[k] for k in ("valid","blank","null"))
                assert residual>=0 and facts["cast"]<=facts["eligible"],(uf,nr,facts)
                facts["annulled"]=facts.pop("QT_TOTAL_VOTOS_ANULADOS")
                facts["annulledUnderReview"]=facts.pop("QT_TOTAL_VOTOS_ANUL_SUBJUD")
                separate = facts.pop("QT_VOTOS_ANULADOS_APU_SEP")
                assert residual==facts["annulled"]+facts["annulledUnderReview"]+separate, (uf,nr)
                if separate:
                    facts["annulledSeparatelyTallied"] = separate
                assert facts.pop("QT_VOTOS")==facts["cast"]
                facts["abstentions"]=facts.pop("QT_ABSTENCOES")
                facts["eligibleUninstalledSections"]=facts.pop("QT_ELEITORES_SECOES_NAO_INSTALADAS")
                assert facts["cast"]+facts["abstentions"]+facts["eligibleUninstalledSections"]==facts["eligible"],(uf,nr,facts)
                facts["technicalNull"]=facts.pop("QT_VOTOS_NULOS_TECNICOS")
                assert facts["technicalNull"]<=facts["null"]
                winners=[i for i,c in enumerate(candidates) if c["result"] in VALID_WIN]
                assert winners==([] if nr==1 and 2 in candidate else [0]),(uf,nr,winners)
                rounds.append({"round":nr,**facts,"candidates":candidates})
            out["states"].append({"code":uf,"name":name,"rounds":rounds})
    assert len(out["states"])==27
    assert sum(len(s["rounds"]) for s in out["states"])==round_count
    return out
if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("folder",type=Path)
    ap.add_argument("--year", type=int, choices=CYCLES, default=2022)
    args=ap.parse_args()
    result=main(args.folder,args.year)
    states=result.pop("states")
    compact=lambda data: json.dumps(data,ensure_ascii=False,separators=(",",":"))
    print(compact(result)[:-1]+',\n"states":[\n'+',\n'.join(map(compact,states))+'\n]}')
