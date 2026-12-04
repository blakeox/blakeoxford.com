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
- Preserve the source table and record later decisions separately. For Jínova (municipal district 366), the 2024 table awards two seats to PRM and allies and one to PLD; PRM's second quotient tied FP's first at 574. [A subsequent report](https://www.diariolibre.com/politica/jce/2024/04/08/el-desempate-realizado-de-la-jce-en-vocalia-de-san-juan/2667232) describes a later tie-break in favor of FP; verify the JCE decision before treating the roster as final.
- Do not copy personal identifiers from election rosters or attach raw workbooks to Atlas.
