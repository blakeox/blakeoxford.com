# Brazil 2022 first-round supplement

The PPEG archive snapshot in the Atlas omits one candidate from Brazil's 2022 first round. The comparison view uses the complete TSE candidate return instead; it does not rewrite the archive or imply that the archive map has complete candidate coverage.

`brazil-2022-first.json` records the official archive URL, digest, member, candidate totals and valid-vote denominator. To reproduce the check, download the ZIP from the URL recorded there and run:

```sh
python3 atlas/managed/comparison/sources/extract_brazil_2022.py /path/to/votacao_candidato_munzona_2022.zip
```

The verifier checks the digest, first-round national election and office codes, election date, valid-vote destination, all 27 states plus overseas (`ZZ`), candidate labels and vote totals. TSE can regenerate archives, so a digest mismatch requires source review before changing the pin. The original archive map may still omit Léo Péricles; the supplement is used only in comparison outputs.
