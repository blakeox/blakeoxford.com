# Brazil 2022 first-round supplement

The PPEG archive snapshot in the Atlas omits one candidate from Brazil's 2022 first round. The comparison view uses the complete TSE candidate return instead; it does not rewrite the archive or imply that the archive map has complete candidate coverage.

`brazil-2022-first.json` records the official archive URL, digest, member, candidate totals and valid-vote denominator. To reproduce the check, download the ZIP from the URL recorded there and run:

```sh
python3 atlas/managed/comparison/sources/extract_brazil_2022.py /path/to/votacao_candidato_munzona_2022.zip
```

The verifier checks the digest, first-round national election and office codes, election date, valid-vote destination, all 27 states plus overseas (`ZZ`), candidate labels and vote totals. TSE can regenerate archives, so a digest mismatch requires source review before changing the pin. The original archive map may still omit Léo Péricles; the supplement is used only in comparison outputs.

# Uruguay 2024 first-round supplement

The PPEG snapshot omits Partido Avanzar Republicano. The electoral court's signed Act 10755 and the national statistics agency's table give all 11 national party totals, including 1,909 votes for that party and 2,324,147 votes in total. The statistics table defines this denominator as votes for parties and excludes ballots containing only a referendum choice. The official journal identifies Felipe Martín Pérez Banchero as the party's presidential candidate. The comparison supplement records these sources and leaves the incomplete archive and map unchanged.

# Paraguay 2023 presidential supplement

`paraguay-2023-first.json` transcribes all 13 list totals from the signed TSJE Acuerdo y Sentencia 15/2023, printed page 82 (PDF page 83), archived by Paraguay's legislative digest. The source SHA-256 pins the 112-page scanned copy reviewed. The 2,939,087 list votes plus 68,288 blank and 13,694 invalid ballots equal 3,021,069 ballots cast. The signed table labels lists rather than individual candidates, so the comparison uses list names and explicitly identifies them as such. The incomplete archive and its map are unchanged.
