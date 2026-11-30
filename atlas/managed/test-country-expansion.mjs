import assert from 'node:assert/strict';

const base = process.env.ATLAS_TEST_URL;
assert.ok(base, 'Set ATLAS_TEST_URL to a running Atlas instance');
async function response(path) {
  const result = await fetch(new URL(path, base), { signal: AbortSignal.timeout(20_000) });
  assert.equal(result.status, 200, path);
  return result;
}
const html = async (path) => (await response(path)).text();
const data = async (path) => (await response(path)).json();

const [home, countries, timelines, iberia] = await Promise.all(
  ['/', '/countries', '/timelines', '/iberia'].map(html),
);
assert.match(home, /23<\/strong> Latin American countries/);
assert.match(home, /href="\/iberia"/);
assert.doesNotMatch(countries, /href="\/countries\/(?:esp|prt)"/);
assert.doesNotMatch(timelines, /href="\/timelines\/(?:esp|prt)"/);
for (const [slug, name] of [['esp', 'Spain'], ['prt', 'Portugal']]) {
  assert.ok(iberia.includes('href="/iberia/' + slug + '"'));
  const [page, exportData] = await Promise.all([
    html('/iberia/' + slug), data('/iberia/' + slug + '.json'),
  ]);
  assert.ok(page.includes(name));
  assert.equal(exportData.scope, 'iberian_peer');
  assert.equal(exportData.included_in_latin_america_totals, false);
  assert.equal(exportData.iso3, slug.toUpperCase());
  assert.ok(exportData.elections.length > 0);
}

const [mexico, table, mexicoCsv, congress, archive] = await Promise.all([
  html('/compare/mex'),
  data('/compare-mexico.json'),
  (await response('/compare-mexico.csv')).text(),
  html('/timelines/mex/congress'),
  data('/timelines/mex.json'),
]);
assert.match(mexico, /Mexico/);
assert.match(mexico, /2018/);
assert.match(mexico, /2024/);
assert.match(mexicoCsv, /2018/);
assert.equal(table.districts.length, 32);
for (const row of table.districts) {
  assert.ok(row.years['2018'] && row.years['2024']);
  assert.ok(Number.isFinite(row.metrics.turnout.changePp) || row.metrics.turnout.changePp === null);
}
assert.match(congress, /seats won/i);
assert.equal(archive.congress_seat_results.length, 2);
for (const row of archive.congress_seat_results) {
  assert.equal(row.party_seats.reduce((sum, party) => sum + party.seats_won, 0), row.seats_at_stake);
  assert.equal(row.seats_at_stake, row.chamber_size);
}
const arg = await data('/timelines/arg.json');
assert.ok(arg.congress_seat_results.every((row) => row.seats_at_stake < row.chamber_size));
for (const timeline of [arg, await data('/timelines/chl.json')]) {
  for (const status of ['election_interruption', 'restricted_ballot', 'archive_gap']) {
    assert.ok(timeline.events.some((event) => event.type === status && event.url.startsWith('https://')));
  }
}
for (const slug of ['arg', 'mex']) {
  const [profile, timeline] = await Promise.all([html('/countries/' + slug), html('/timelines/' + slug)]);
  assert.ok(profile.includes('href="/timelines/' + slug + '/congress"'));
  assert.ok(timeline.includes('href="/countries/' + slug + '"'));
}
console.log('Country navigation, Mexico comparison, congressional results and separate Iberian coverage passed.');
