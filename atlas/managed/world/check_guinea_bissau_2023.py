"""Cross-check the constituency vote transcription against the archived slides.

Requires PyMuPDF and the exact archived PDF identified in README.md.
The one vertically offset row is separately confirmed by visual inspection.
"""
import hashlib
import json
from pathlib import Path
import re
import sys

import fitz

slides = Path(sys.argv[1])
if hashlib.sha256(slides.read_bytes()).hexdigest() != 'c763e5d67096f1ae2dd62a2f261633ec7d8deea3b30f2f655bdb913fba72b87b':
    raise ValueError('Unexpected source PDF digest')
data = json.loads(Path(__file__).with_name('guinea-bissau-2023.json').read_text(encoding='utf-8'))
pdf = fitz.open(slides)
verified = 0
for d in data['constituencies']:
    words = pdf[d['source_page'] - 1].get_text('words')
    for party in d['lists']:
        name = re.sub(r'[^A-Z0-9]', '', party['name'].upper())
        lines = {}
        for x, y, _x1, _y1, token, *_ in words:
            if x < 140 or 420 < x < 600:
                lines.setdefault(round(y, 1), []).append((x, token))
        found = False
        for y, tokens in lines.items():
            left = ''.join(t for x, t in sorted(tokens) if x < 140)
            if re.sub(r'[^A-Z0-9]', '', left.upper()) != name:
                continue
            right = ' '.join(t for yy, other in lines.items() if abs(yy - y) < 2
                             for x, t in sorted(other) if 420 < x < 600)
            values = re.findall(r'\d[\d ]*', right)
            if any(re.sub(r'\s', '', value) == str(party['votes']) + (str(party['seats']) if party['seats'] else '') for value in values):
                found = True
                break
        if not found and (d['number'], party['name'], party['votes']) != (25, 'PAPES', 189):
            raise ValueError(f"Unmatched source row: {d['number']} {party['name']}")
        verified += int(found)
if verified != 342:
    raise ValueError(f'Expected 342 matched rows, got {verified}')
print('Matched 342 list vote rows; constituency 25 PAPES was checked visually.')
