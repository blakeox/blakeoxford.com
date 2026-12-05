# Chile regional governor results

The published data covers the decisive round for each of the 16 regions in
2021 and 2024. It does not include first rounds superseded by runoffs or
other offices. Workbook numbers for regions are kept as published.

To reproduce `chile-governors.json`, download the workbooks from
`chile-governor-workbooks.txt`, using its first column as each file's
local name and adding `.xlsx`. Save TRICEL's 2024 first-round judgment
(817/2024) as `24-r1.pdf`. From the download directory run
`python /path/to/source_tools/chile_governors.py > chile-governors.json`
with `openpyxl` installed. The three first-round 2021 and five first-round
2024 races were selected using TRICEL's declarations. The 2024 five were
transcribed from the decision tables on pages 4–5, 10, 12 and 13, and checked
by reconciling all candidate counts with the published valid counts and
valid/blank/null with all ballots. The PDF input is pinned by SHA-256. The
workbook SHA-256 for every published row group is recorded in the JSON.

Candidate shares do not represent shares of all registered voters. Treat
blank pact values and the three unavailable registered totals as untranscribed,
not as independents or zeros.
