import assert from 'node:assert/strict';
const base = process.env.ATLAS_TEST_URL;
const origin = 'https://atlas.blakeoxford.com';
assert.ok(base, 'Run the managed Worker integration suite.');

const get = (path) => globalThis.fetch(base + path, { redirect: 'manual', signal: globalThis.AbortSignal.timeout(10000) });
const sitemap = await get('/sitemap.xml');
assert.equal(sitemap.status, 200);
const xml = await sitemap.text();
const paths = [...xml.matchAll(/<loc>https:\/\/atlas\.blakeoxford\.com([^<]*)<\/loc>/g)].map((match) => match[1]);
assert.ok(paths.length > 100, 'Sitemap should cover the real public HTML pages.');
assert.equal(new Set(paths).size, paths.length);
for (const path of ['/', '/world', '/world/arg-not-a-page', '/404', '/mcp', '/index.html']) {
  assert.equal(paths.includes(path), ['/', '/world'].includes(path), path);
}
for (let i = 0; i < paths.length; i += 8) {
  await Promise.all(paths.slice(i, i + 8).map(async (path) => {
    const res = await get(path);
    assert.equal(res.status, 200, path);
    const head = (await res.text()).split('</head>', 1)[0];
    assert.ok(head.includes(`rel="canonical" href="${origin}${path}"`), path);
    assert.equal((head.match(/rel="canonical"/g) || []).length, 1, path);
    assert.match(head, /<meta name="description" content="[^"]+"/, path);
    assert.match(head, /<meta property="og:title" content="[^"]+"/, path);
    const data = JSON.parse(head.match(/<script type="application\/ld\+json">(.*?)<\/script>/s)[1]);
    assert.equal(data.url, origin + path, path);
  }));
}
assert.match(await (await get('/robots.txt')).text(), /Sitemap: https:\/\/atlas\.blakeoxford\.com\/sitemap\.xml/);
const card = await get('/social-card.jpg');
assert.equal(card.status, 200);
assert.match(card.headers.get('content-type'), /^image\/jpeg/);
assert.ok((await card.arrayBuffer()).byteLength > 5000);
const world = await (await get('/world')).text();
assert.match(world, /<h1>World election profiles<\/h1>/);
for (const slug of ['ago', 'cpv', 'gnq', 'gnb', 'moz', 'stp', 'tls']) {
  assert.ok(world.includes(`href="/world/${slug}"`), slug);
}
const missing = await get('/world/arg-not-a-page');
assert.equal(missing.status, 404);
const fallback = await missing.text();
assert.match(fallback, /<h1>Page not found<\/h1>/);
assert.match(fallback, /name="robots" content="noindex"/);
assert.match(fallback, /href="\/countries"/);
assert.equal((await get('/index.html')).status, 308);
assert.equal((await get('/mcp')).status, 405);
console.log(`Atlas sitemap, canonical metadata for ${paths.length} routes, world index, and true 404 passed.`);
