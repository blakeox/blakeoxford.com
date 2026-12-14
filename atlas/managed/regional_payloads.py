"""Derive browser view payloads from the canonical published election archive."""

import json

VIEW_NAMES = ('pres', 'leg', 'blocs', 'context')


def write_regional_views(target, votes):
    for view in VIEW_NAMES:
        frame = {}
        for code, country in votes.items():
            rows = {key: country[key] for key in ('name', 'region', 'note', 'url') if key in country}
            rows['available'] = {mode: bool(country[mode]) for mode in VIEW_NAMES if mode != 'context'}
            if view != 'context':
                rows[view] = country[view]
            frame[code] = rows
        (target / f'global-map-{view}.json').write_text(
            json.dumps(frame, ensure_ascii=False, separators=(',', ':'), allow_nan=False) + '\n',
            encoding='utf-8',
        )
