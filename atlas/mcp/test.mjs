import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {request as httpRequest} from 'node:http';
const live=process.argv.includes('--live');
const base=process.env.ATLAS_TEST_URL??'https://atlas.blakeoxford.com';
const http=live||!!process.env.ATLAS_TEST_URL;
const worker=http?null:(await import('../mcp-release/bundle.mjs')).default;
const manifest=http?{}:JSON.parse(await readFile(new URL('../mcp-release/manifest.json',import.meta.url)));
const env={ATLAS_ASSETS:{async get(name){
 const entry=Object.entries(manifest).find(([p,v])=>(v.key??p)===name);
 if(!entry)return null;
 const [p,v]=entry;
 const b=await readFile(new URL((v.key?.startsWith('mcp-v1/')?'../mcp-release/objects/':'../styled/')+p,import.meta.url));
 return {body:new Blob([v.key?.startsWith('mcp-v1/')?b:await new Response(new Blob([b]).stream().pipeThrough(new CompressionStream('gzip'))).arrayBuffer()]).stream()};
}}};
function testLocal(url,options){
 return new Promise((resolve,reject)=>{
  const req=httpRequest(url,{method:options.method,headers:options.headers,timeout:15000},res=>{
   const parts=[];
   res.on('data',d=>parts.push(d));
   res.on('end',()=>resolve(new Response([202,204,304].includes(res.statusCode)?null:Buffer.concat(parts),{status:res.statusCode,headers:res.headers})));
   res.on('error',reject);
  });
  req.on('timeout',()=>req.destroy(Error('Local request timed out.')));
  req.on('error',reject);
  req.end(options.body);
 });
}
const f=(path,opt={})=>{
 const options={...opt,headers:{...(live?{}:{host:'atlas.blakeoxford.com'}),...opt.headers}};
 return live?fetch(base+path,{...options,signal:AbortSignal.timeout(35000)}):http?testLocal(base+path,options):worker.fetch(new Request(base+path,options),env);
};
let seq=0;
async function rpc(method, params={}, {modern=false, notification=false, ...extraHeaders}={}){
 const h={'content-type':'application/json',accept:'application/json, text/event-stream',...extraHeaders};
 if(modern){h['MCP-Protocol-Version']='2026-07-28';h['Mcp-Method']=method;if(method==='tools/call')h['Mcp-Name']=params.name;params={...params,_meta:{'io.modelcontextprotocol/protocolVersion':'2026-07-28','io.modelcontextprotocol/clientInfo':{name:'atlas-test',version:'1'},'io.modelcontextprotocol/clientCapabilities':{}}};}
 const r=await f('/mcp',{method:'POST',headers:h,body:JSON.stringify({jsonrpc:'2.0',...(!notification?{id:++seq}:{}),method,params})});
 if(r.status===202)return {status:202};
 if(r.headers.get('content-type')?.includes('text/event-stream')){
  const events=(await r.text()).split(/\r?\n/).filter(x=>x.startsWith('data:')).map(x=>JSON.parse(x.slice(5)));
  return events.find(x=>Object.hasOwn(x,'id'));
 }
 return r.json();
}
assert.equal((await f('/mcp')).status,405);
assert.equal((await f('/mcp',{method:'POST',headers:{origin:'https://example.org'}})).status,403);
assert.equal((await f('/mcp',{method:'POST',headers:{'content-type':'application/json'},body:'x'.repeat(33000)})).status,413);
assert.equal((await f('/mcp',{method:'POST',headers:{'content-type':'application/json'},body:'{'})).status,400);
for(const v of ['2025-03-26','2025-06-18','2025-11-25'])assert.equal((await rpc('initialize',{protocolVersion:v,clientInfo:{name:'fixture-test',version:'1.0.0'},capabilities:{}})).result.protocolVersion,v);
assert.equal((await rpc('notifications/initialized',{}, {notification:true})).status,202);
assert.equal((await rpc('server/discover',{},{modern:true})).result.supportedVersions[0],'2026-07-28');
assert.equal((await rpc('tools/list',{}, {modern:true})).result.resultType,'complete');
const tools=(await rpc('tools/list')).result.tools;assert.equal(tools.length,9);assert.ok(tools.every(x=>x.annotations.readOnlyHint));
const call=async (name,args={},modern=false)=>{const res=await rpc('tools/call',{name,arguments:args},{modern});assert.ok(res.result?.structuredContent,JSON.stringify(res));return res.result.structuredContent;};
assert.equal((await call('list_coverage')).countries.length,23);
assert.equal((await call('list_coverage',{region:'Central America'})).countries.length,7);
assert.equal((await call('list_coverage',{region:'Caribbean'})).countries.length,3);
assert.equal((await call('presidential_results',{country:'Mexico',year:2024})).firstRound.items[0].sharePct,61.185);
assert.equal((await call('presidential_results',{country:'Haiti',year:2016})).firstRound.total,28);
assert.match((await call('presidential_results',{country:'Cuba'})).coverageNote,/Assembly|Asamblea/i);
const arg=await call('presidential_results',{country:'argentina',year:2023},true);assert.equal(arg.runoff.items[0].sharePct,55.651);assert.equal(arg.firstRound.items[0].candidate,'Sergio Massa');assert.match(arg.sources[0].url,/electoral.gov.ar/);
assert.equal((await call('presidential_results',{country:'VEN',year:2024})).status,'not_in_atlas');
if (http) {
 const record=await call('presidential_results',{country:'CRI',year:2026,limit:25});
 assert.equal(record.firstRound.date,'2026-02-01');
 assert.equal(record.firstRound.total,20);
 assert.equal(record.firstRound.items[0].candidate,'Laura Virginia Fernández Delgado');
 assert.equal(record.firstRound.items[0].sharePct,48.535);
 assert.equal(record.firstRound.items.reduce((n,row)=>n+row.votes,0),2561343);
 assert.equal(record.runoff,null);
 assert.equal(record.sources[0].url,'https://www.tse.go.cr/juris/relevantes/1876-E11-2026.html');
 for(const url of ['/elections','/countries/cri'])assert.match(await (await f(url)).text(),/Laura Virginia Fernández Delgado/);
 const data=await (await f('/regional-votes.json')).json();
 assert.equal(data.CRI.pres.at(-1).validVotes,2561343);
 assert.equal(data.CRI.pres.at(-1).status,'certified');
 assert.equal(data.CRI.pres.at(-1).ballotsCast,2583185);
 assert.equal(data.CRI.pres.at(-1).date,'2026-02-01');
 const leg=await call('legislative_constituencies',{country:'CRI',limit:10});
 assert.equal(leg.election.date,'2026-02-01');
 assert.equal(leg.election.status,'certified');
 assert.equal(leg.election.validVotes,2544626);
 assert.equal(leg.election.seatTotal,57);
 assert.equal(leg.election.nationalSeats.find(e=>e.party==='PUEBLO SOBERANO').seats,31);
 assert.equal(leg.sources[0].url,'https://www.tse.go.cr/juris/electorales/2363-E11-2026.html');
 assert.equal(leg.items.length,7);
 assert.equal(leg.items.reduce((sum,p)=>sum+p.validVotes,0),2544626);
 assert.equal(leg.items.flatMap(p=>p.seats).reduce((sum,p)=>sum+p.seats,0),57);
 assert.equal(new Set(data.CRI.leg.at(-1).areas.map(a=>a[4])).size,7);
 const criHtml=await (await f('/countries/cri')).text();
 assert.match(criHtml,/2,544,626 valid votes/);
 assert.match(criHtml,/<caption>Certified seats by party and province · 2026<\/caption>/);
 assert.match(criHtml,/<th scope="row">PUEBLO SOBERANO<\/th><td>31<\/td>/);
 assert.match(await (await f('/elections')).text(),/7 provinces<\/strong><b>57 seats/);
}
assert.ok((await call('voting_bloc_trend',{country:'Chile',start_year:1993,end_year:2018})).observations.length>4);
const elec=await call('legislative_constituencies',{country:'SLV',limit:1});assert.equal(elec.items.length,1);assert.equal(elec.nextOffset,1);
const area=await call('legislative_constituencies',{country:'SLV',election_id:elec.election.id,area_index:0,limit:1});assert.ok(area.result.parties.items[0].votes>0);
const top=await call('argentina_2023_local',{rank_candidate:'Milei',limit:3});assert.equal(top.total,24);assert.equal(top.items[0].name,'Córdoba');assert.ok(top.items[0].results.runoff.candidates[0].sharePct>74);
const prov=await call('argentina_2023_local',{province:'CABA',section_id:'13',limit:1});assert.ok(prov.items[0].results.runoff.reportedBallots>0);
const circuit=await call('argentina_2023_local',{province:'1',section_id:'13',circuit_id:prov.items[0].id});assert.equal(circuit.level,'circuit');
const context=await call('country_context',{countries:['Argentina','Brazil','Belize']});assert.equal(context.countries[0].indicators.find(x=>x.key==='NY.GDP.PCAP.CD').value.toFixed(2),'14261.85');assert.equal(context.countries[2].indicators.find(x=>x.key==='GC.XPN.TRFT.ZS').value,null);
assert.ok((await call('argentina_province_context',{province:'Cordoba'})).data.economy);
assert.ok((await call('atlas_methodology')).sources.length>4);
const comparison = await (await f('/compare-argentina.json')).json();
const district = await call('argentina_election_comparison', {province:'Cordoba'});
assert.equal(district.total, 1);
assert.deepEqual(district.items[0], comparison.districts.find(x => x.id === '4'));
assert.match(district.atlas, /district=4/);
assert.equal((await call('argentina_election_comparison', {limit:1})).total, 24);
assert.ok((await rpc('tools/call',{name:'argentina_election_comparison',arguments:{province:'not-a-district'}})).result.isError);

assert.ok((await rpc('tools/call',{name:'country_context',arguments:{countries:['ARG'],extra:'x'}})).result.isError);
assert.ok((await rpc('tools/call',{name:'argentina_2023_local',arguments:{province:'../../private'}})).result.isError);
for(const u of ['/','/regional','/argentina','/local','/context','/south-america','/connect','/elections','/countries','/countries/arg','/countries/cub','/compare','/argentina-history','/countries/chl','/chile-history']){
 const r=await f(u);assert.equal(r.status,200,u);const html=await r.text();assert.match(html,/href="\/connect"/);if(u==='/'){assert.match(html,/The political geography of Latin America/);assert.match(html,/href="\/regional"/);} if(u==='/countries'){assert.match(html,/href="\/countries\/arg"/);assert.match(html,/href="\/countries\/cub"/);} if(u==='/elections'){assert.match(html,/<h1>Recent elections<\/h1>/);} if(u==='/connect'){assert.match(html,/Streamable HTTP/);assert.match(html,/https:\/\/atlas\.blakeoxford\.com\/mcp/);}
}
const chile = await f('/chile-history.json');
assert.equal(chile.status, 200);
const history = await chile.json();
assert.equal(history.plebiscite_1988.regions.length, 13);
assert.equal(history.presidential_1925.provinces.length, 22);
assert.equal(history.presidential_1925.national.figueroa, 185987);
assert.equal(history.presidential_1989.national.valid, 6979859);
assert.equal(history.plebiscite_1988.national.no, 3967579);
assert.equal(history.events.find(e => e.date === '1973-09-11').end, '1990-03-11');
console.log('MCP transport, all 9 tools, input safety, and 16 Atlas paths passed',live?'(live)':http?'(local Cloudflare runtime)':'(legacy R2 fixture)');

const directory = await f('/timelines');
assert.equal(directory.status, 200);
assert.match(await directory.text(), /<h1>Country election timelines<\/h1>/);
const slugs = ['arg','blz','bol','bra','chl','col','cri','cub','dom','ecu','gtm','guy','hnd','hti','mex','nic','pan','per','pry','slv','sur','ury','ven'];
for (const slug of slugs) {
 const profile = await f('/countries/'+slug);
 assert.equal(profile.status, 200);
 assert.ok((await profile.text()).includes('href="/timelines/'+slug+'"'));
 const congressPath = '/timelines/'+slug+'/congress';
 const [page, data, congress] = await Promise.all([f('/timelines/'+slug), f('/timelines/'+slug+'.json'), f(congressPath)]);
 assert.equal(congress.status, 200, slug);
 const congressHtml = await congress.text();
 assert.match(congressHtml, /aria-label="Chambers"/);
 assert.ok(!congressHtml.includes('data-event="presidential"'));
 assert.equal(page.status, 200, slug);
 assert.match(await page.text(), /A missing year is not evidence that voting stopped/);
 assert.equal(data.status, 200, slug);
 const timeline = await data.json();
 assert.equal(timeline.code, slug.toUpperCase());
 assert.equal(timeline.scope, 'selected_archive_records');
 assert.equal(timeline.congress_href, congressPath);
 assert.ok(timeline.events.length > 0, slug);
 const dates = timeline.events.map(e=>e.date);
 assert.deepEqual(dates, [...dates].sort().reverse());
 for (const e of timeline.events) {
  assert.ok(e.source);
  assert.match(e.date, /^\d{4}(-\d{2}(-\d{2})?)?$/);
  if (e.type === 'senate') assert.equal(e.chamber, 'upper');
  if (e.seats_at_stake !== undefined) assert.ok(Number.isInteger(e.seats_at_stake) && e.seats_at_stake > 0);
  if (e.href) {
   const peru2026 = slug === 'per' && ((e.date === '2026-04-12' && e.href === '/countries/per/presidential-2026') ||
    (e.date === '2026-06-07' && e.href === '/countries/per/presidential-2026#runoff'));
   const costaRicaAreas = slug === 'cri' && e.type === 'presidential' &&
    ((e.date === '2026-02-01' && e.href === '/countries/cri/presidential-2026') || (e.date === '2022-02-06' && e.href === '/countries/cri/presidential-2022'));
   const brazil2026 = slug === 'bra' &&
    ((e.type === 'presidential' && e.date === '2026-10-04' && e.href === '/countries/bra/presidential-2026#first-round') ||
     (e.type === 'runoff' && e.date === '2026-10-25' && e.href === '/countries/bra/presidential-2026#runoff'));
   assert.ok((peru2026 || costaRicaAreas || brazil2026 || e.href.startsWith('/regional?')) && !e.href.includes('&amp;'));
   if (brazil2026) {
    const response = await f(e.href.split('#')[0] + '.json');
    assert.equal(response.status, 200);
    assert.match(response.headers.get('content-type'), /application\/json/);
    const record = await response.json();
    assert.deepEqual(record.rounds.map(r => r.valid_votes), [119300788, 124082273]);
   }
  }
 }
 if (slug === 'cub') {
  assert.deepEqual(timeline.events.filter(e=>!(e.type in timeline.coverage_categories)).map(e=>e.type), ['indirect','assembly_ballot']);
  assert.equal(timeline.events.find(e=>e.type==='assembly_ballot').seats_at_stake,470);
 }
 if (slug === 'arg') {
  assert.equal(timeline.extended_history, '/argentina-history');
  const election = timeline.events.filter(e=>e.date==='2025-10-26');
  assert.deepEqual(election.map(e=>[e.type,e.seats_at_stake]), [['senate',24],['legislative',127]]);
  assert.equal(timeline.events.filter(e=>e.type==='senate').length,3);
 }
 if (slug === 'per') {
  const election = timeline.events.filter(e=>e.date==='2026-04-12' && ['senate','legislative'].includes(e.type));
  assert.deepEqual(election.map(e=>[e.type,e.seats_at_stake]), [['senate',60],['legislative',130]]);
  assert.ok(timeline.events.some(e=>e.date==='2026-04-12' && e.type==='presidential' && e.href==='/countries/per/presidential-2026'));
 }
 if (slug === 'mex') {
  const election = timeline.events.filter(e=>e.type==='legislative' && e.date.startsWith('2024-06'));
  assert.equal(election.length,1);
  assert.equal(election[0].date,'2024-06-02');
  assert.ok(election[0].href && election[0].official_url);
 }
 if (slug === 'ecu') assert.ok(timeline.events.some(e=>e.chamber==='unicameral' && e.seats_at_stake===151));
 if (slug === 'hti') {
  const senate=timeline.events.find(e=>e.date==='2015-08-09' && e.type==='senate');
  assert.equal(senate.seats_at_stake,20);
  assert.match(senate.note,/not all elected/);
 }
 if (slug === 'chl') assert.equal(timeline.extended_history, '/chile-history');
 if (slug === 'bra') assert.equal(timeline.extended_history, '/brazil-history');
 if (slug === 'blz') assert.ok(timeline.events.every(e=>e.type==='legislative'||e.type==='archive_gap'));
}
console.log('All 23 country timeline pages, JSON exports and congressional views passed.');
const brazilResponse = await f('/brazil-history.json');
assert.equal(brazilResponse.status, 200);
const brazil = await brazilResponse.json();
assert.equal(brazil.events.length, 22);
const brazilEvents = Object.fromEntries(brazil.events.map(e => [e.date, e]));
assert.equal(brazilEvents['1937-11-10'].kind, 'no_vote');
assert.equal(brazilEvents['1963-01-06'].kind, 'referendum');
assert.equal(brazilEvents['1985-01-15'].kind, 'college');
assert.equal(brazilEvents['1989-12-17'].kind, 'runoff');
