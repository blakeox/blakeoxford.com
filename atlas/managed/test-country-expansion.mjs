import assert from 'node:assert/strict';
import { URL } from 'node:url';

const base = process.env.ATLAS_TEST_URL;
assert.ok(base, 'Set ATLAS_TEST_URL to a running Atlas instance');
async function response(path) {
  const result = await globalThis.fetch(new URL(path, base), { signal: globalThis.AbortSignal.timeout(20_000) });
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


const ledger = await data('/coverage.json');
assert.equal(ledger.latin_america_count, 23);
assert.equal(ledger.latin_america.length, 23);
assert.deepEqual(ledger.iberian_peers.map((r) => r.code), ['ESP', 'PRT']);
const coveragePage = await html('/coverage');
assert.match(coveragePage, /Election coverage by country/);
assert.match(coveragePage, />1 documented type<\/a>/);
assert.match(coveragePage, />[2-9] documented types<\/a>/);
assert.doesNotMatch(coveragePage, />1 documented types<\/a>/);
assert.ok(ledger.latin_america.every((r) => r.sourced_congressional_dates > 0));
assert.ok(ledger.latin_america.every((r) => r.historical_annotations.length > 0));
for (const row of ledger.iberian_peers) {
  assert.equal(row.included_in_latin_america_totals, false);
  assert.match(await html(row.compare), /Compare/);
  const peerComparison = await data(row.compare + '.json');
  assert.equal(peerComparison.included_in_latin_america_totals, false);
}

assert.match(await html('/timeline-filter-v1.js'), /data-timeline-records/);
for (const row of ledger.latin_america) {
  const [timelinePage, timelineData] = await Promise.all([html(row.timeline), data(row.timeline + '.json')]);
  assert.match(timelinePage, /data-timeline-filter hidden/);
  assert.ok(timelinePage.includes(`All records (${timelineData.events.length})`));
  assert.equal([...timelinePage.matchAll(/data-group="/g)].length, timelineData.events.length);
  assert.ok(row.compare);
  const page = await html(row.compare);
  assert.match(page, /<h1>.*[Cc]ompar/);
  if (['ARG', 'MEX'].includes(row.code)) continue;
  const comparison = await data(row.compare + '.json');
  assert.equal(comparison.status, row.comparison_status);
  assert.equal(comparison.pair_count > 0, comparison.status === 'available');
  if (!comparison.pair_count) assert.ok(comparison.reason);
  if (row.legislative_comparison_href) {
    assert.equal(comparison.legislative_comparison_href, row.legislative_comparison_href);
    assert.ok(page.includes('href="' + row.legislative_comparison_href + '"'));
    const chamber = await html(row.legislative_comparison_href);
    assert.match(chamber, /Compare legislative elections/);
    for (const view of [timelinePage, await html(row.congress), page, chamber]) {
      assert.match(view, /data-country-map data-map-mode="leg"[^>]*(?:[?&]|&amp;)view=leg(?:[&#]|"|&amp;)/);
    }
  }
}
assert.deepEqual(ledger.latin_america.filter((r) => r.legislative_comparison_href).map((r) => r.code).sort(), ['BLZ', 'GUY', 'SUR']);
assert.deepEqual(ledger.latin_america.filter((r) => !r.party_seat_tables).map((r) => r.code).sort(), ['CUB', 'HTI']);
console.log('All 25 country comparisons or explicit gaps, timelines, seat coverage and Iberian peer routes passed.');

const slvMunicipal = '/countries/slv/municipal';
const [slvProfile, slvPage, slvExport, slvCsv] = await Promise.all([
  html('/countries/slv'), html(slvMunicipal), data(slvMunicipal + '.json'), html(slvMunicipal + '.csv'),
]);
assert.ok(slvProfile.includes('href="' + slvMunicipal + '"'));
assert.match(slvPage, /Same place, different councils/);
for (const [date, count, valid] of [['2021-02-28', 262, 2644902], ['2024-03-03', 44, 1616216]]) {
  const contests = slvExport.contests.filter(c => c.election_date === date);
  assert.equal(contests.length, count);
  assert.equal(contests.reduce((sum, c) => sum + c.valid_votes, 0), valid);
}
const centro = slvExport.contests.filter(c => c.department_id === 1 && c['2024_municipality_id'] === 4);
assert.equal(centro.length, 6);
assert.equal(centro.filter(c => c.election_date === '2021-02-28').reduce((sum, c) => sum + c.valid_votes, 0), 342515);
assert.match(slvCsv, /2024-03-03,1,San Salvador,4,San Salvador Centro,4,192389,N,96750,1,1,5,2/);
const guyanaRdc = '/countries/guy/regional-councils';
const [guyanaProfile, guyanaPage, guyanaData, guyanaCsv] = await Promise.all([
  html('/countries/guy'), html(guyanaRdc), data(guyanaRdc + '.json'), html(guyanaRdc + '.csv'),
]);
assert.ok(guyanaProfile.includes('href="' + guyanaRdc + '"'));
assert.match(guyanaPage, /Regional Democratic Councils/);
assert.equal(guyanaData.regions.length, 10);
for (const [cycle, valid] of [[0, 459155], [1, 437260]]) {
  const results = guyanaData.regions.map(region => region.results[cycle]);
  assert.equal(results.reduce((n, result) => n + result.valid, 0), valid);
  assert.equal(results.flatMap(result => result.lists).reduce((n, row) => n + row[2], 0), 205);
}
assert.match(guyanaCsv, /Demerara-Mahaica,2025-09-01,PPP\/C,87028,17,180808/);
const blzMunicipal = '/countries/blz/municipal';
const [blzProfile, blzPage, blzExport, blzCalendar] = await Promise.all([
  html('/countries/blz'), html(blzMunicipal), data(blzMunicipal + '.json'), data('/upcoming.json'),
]);
assert.ok(blzProfile.includes('href="' + blzMunicipal + '"'));
assert.match(blzPage, /multiple councillors/);
assert.equal(blzExport.contests.length, 18);
const blzSi = blzExport.contests.filter(r => r.municipality === 'San Ignacio/Santa Elena');
assert.deepEqual(blzSi.map(r => r.udp_councillors), [1, 5]);
assert.equal(blzSi[1].mayor_marks, 7649);
assert.equal(blzSi[1].candidates.find(c => c.office === 'mayor' && c.elected).marks, 4259);
const blzEvent = blzCalendar.events.find(r => r.id === 'blz-municipal');
assert.equal(blzEvent.date, '2027-03-03');
assert.equal(blzEvent.confidence, 'announced');

const pryDepartments = '/countries/pry/departments';
const [pryProfile, pryPage, pryExport, pryCsv] = await Promise.all([
  html('/countries/pry'), html(pryDepartments), data(pryDepartments + '.json'), html(pryDepartments + '.csv'),
]);
assert.ok(pryProfile.includes('href="' + pryDepartments + '"'));
assert.match(pryPage, /all 17 departments/);
assert.match(pryPage, /yearbook.s valid-vote figure includes blank ballots/);
assert.match(pryPage, /San Pedro board list 1 is absent/);
assert.match(pryPage, /id="pry-department-11" open/);
assert.equal(pryExport.contests.length, 68);
for (const r of pryExport.contests) {
  assert.equal(r.lists.reduce((n, v) => n + v.votes, 0), r.valid);
  assert.equal(r.valid + r.blank + r.invalid, r.cast);
}
assert.equal(pryExport.contests.filter(r => r.date === '2018-04-22').length, 34);
assert.equal(pryExport.contests.filter(r => r.date === '2023-04-30').length, 34);
const pryBoards = pryExport.contests.filter(r => r.office === 'board' && r.date === '2023-04-30');
assert.equal(pryBoards.length, 17);
assert.equal(pryBoards.flatMap(r => r.lists).reduce((n, r) => n + r.seats, 0), 257);
assert.equal(pryExport.contests.filter(r => r.signed_control_url).length, 68);
assert.deepEqual(pryExport.contests.filter(r => r.date === '2023-04-30' && r.signed_control_url).map(r => r.department_id).sort((a, b) => a - b), Array.from({ length: 17 }, (_, i) => [i + 1, i + 1]).flat());
assert.deepEqual(pryExport.contests.filter(r => r.date === '2023-04-30' && r.department_id === 7).map(r => Number(new URL(r.signed_control_url).hash.slice(6))), [35, 35]);
const pySanPedro18 = pryExport.contests.find(r => r.date === '2018-04-22' && r.department_id === 2 && r.office === 'board');
assert.equal(pySanPedro18.lists.find(v => v.number === '1').votes, 50063);
assert.match(pySanPedro18.supplemental_source_url, /#page=88$/);
assert.deepEqual(pryExport.contests.filter(r => r.department_id === 2 && r.date === '2023-04-30').map(r => Number(new URL(r.signed_control_url).hash.slice(6))), [14, 15]);
assert.deepEqual(pryExport.contests.filter(r => r.department_id === 3 && r.date === '2023-04-30').map(r => Number(new URL(r.signed_control_url).hash.slice(6))), [18, 19]);
const pryCentral = pryExport.contests.filter(r => r.department_id === 11 && r.date === '2023-04-30');
assert.deepEqual(pryCentral.filter(r => r.office === 'governor').map(r => r.lists[0].votes), [343049]);
assert.deepEqual(pryCentral.filter(r => r.office === 'board').map(r => r.lists.find(v => v.id === 'ANR').seats), [11]);
assert.match(pryCsv, /2023-04-30,11,Central,governor,[^\n]+,https:[^,]+,,CN2023,3,[^\n]+,343049,1/);
