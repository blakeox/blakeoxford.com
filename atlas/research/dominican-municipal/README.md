# Dominican Republic municipal council source staging

This is an offline extraction tool. It does not publish results or change the Atlas build.

| JCE tabulation | Election | Regidor constituencies | Municipal district councils | Regidor seats | Vocal seats |
| --- | --- | ---: | ---: | ---: | ---: |
| [16970](https://jce.gob.do/portaltransparencia/Repositorio?Command=Core_Download&EntryId=16970) | 2020-03-15 extraordinary municipal | 164 | 235 | 1164 | 735 |
| [29915](https://jce.gob.do/portaltransparencia/Repositorio?Command=Core_Download&EntryId=29915) | 2024-02-18 ordinary municipal | 164 | 235 | 1164 | 735 |

Download the PDFs into a scratch directory under the document IDs shown above. Run `pdftotext -layout 16970.pdf 16970.txt` and `pdftotext -layout 29915.pdf 29915.txt`. From that directory, run `python3 /path/to/extract.py`. Outputs are keyed by source and one-based PDF page and contain only list codes, names, votes and printed seat awards.

- `ab2a5ce87b6d0f34ef0af1342abc8d4cee599b40d13fe44c6a1442b501c333e1  seats-16970.json`
- `6a1ea440c3ce5ad943d731ab9fb833a5448acd3f09e81f943e61c4ef7ec1c7d1  seats-29915.json`
- `9e2090ae025aef0f019f95629f0d7698bce417b7a1e5b3bea327e8261323bfa3  16970.pdf`
- `e3e95bc895c9c4b661968532f6c0e59863f61e153e4d45ef70784c5377275f54  29915.pdf`

## Before integrating

- Keep the 2020-02-16 suspension separate from the 2020-03-15 extraordinary election. Never count city council constituencies as separate municipalities.
- Join election-era identifiers before displaying tables or providing data exports. These are list seat allocations, not candidate rosters.
- Preserve printed seat allocations and record any later official changes separately.
- Do not copy personal identifiers from election rosters or attach raw workbooks to Atlas.

## Jínova (municipal district 366), 2024

- **District director:** [JCE's certified tally, p. 186](https://jce.gob.do/portaltransparencia/Repositorio?Command=Core_Download&EntryId=29914#page=186) gives the PNVC-led alliance 1,536 of 2,737 valid votes (56.12%), against 1,201 for FP and allies. The PRM ballot line contributed 1,313 and the PNVC line contributed 33. The [Liga Municipal Dominicana profile](https://municipalidadentusmanos.gob.do/junta-municipal/junta-de-distrito-municipal-de-jinova-d-m/) supplies the name missing from the JCE roster: Aneuri Cordero Mateo, PNVC, with Yonelis Mora Turbi as deputy. Attribute names to LMD and vote counts to JCE.
- **District council:** The [separate JCE tabulation, p. 310](https://jce.gob.do/portaltransparencia/Repositorio?Command=Core_Download&EntryId=29915#page=310) printed two seats for PRM and allies and one for PLD and allies. The LMD profile corroborates the 2–1 lineup and names the officeholders. The final-seat quotients for PRM's second seat and FP's first both equal 574. [TSE/0203/2024](https://visorpdf.tse.do/file-upload/1711146665.pdf#page=9) dismissed a separate recount appeal as late; it did not decide the tie. [Later reporting](https://www.diariolibre.com/politica/jce/2024/04/08/el-desempate-realizado-de-la-jce-en-vocalia-de-san-juan/2667232) conflicts with the printed result and agency roster. Do not infer a tie-break mechanism or override the agency figures without a primary adjudication record.
