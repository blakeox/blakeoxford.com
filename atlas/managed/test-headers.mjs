import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { Miniflare, convertV4MiniflareOptions } from 'miniflare';

// Vite development bypasses static _headers. Exercise the prebuilt assets
// directly with the local Cloudflare runtime and its native asset router.
const output = new globalThis.URL('.cloudflare/output/v1/workers/default/', import.meta.url);
const config = JSON.parse(await readFile(new globalThis.URL('worker.config.json', output), 'utf8'));
const runtime = new Miniflare(convertV4MiniflareOptions({
  name: 'atlas-headers-test',
  modules: true,
  scriptPath: fileURLToPath(new globalThis.URL(`bundle/${config.manifest.mainModule}`, output)),
  compatibilityDate: config.compatibilityDate,
  compatibilityFlags: config.compatibilityFlags,
  assets: {
    directory: fileURLToPath(new globalThis.URL('assets/', output)),
    binding: 'ASSETS',
    run_worker_first: config.assets.runWorkerFirst,
    routerConfig: {has_user_worker: true},
    assetConfig: {
      html_handling: config.assets.htmlHandling,
      not_found_handling: config.assets.notFoundHandling,
    },
  },
}));
try {
  const base = (await runtime.ready).origin;
  const get = (route) => globalThis.fetch(base + route, {redirect: 'manual', signal: globalThis.AbortSignal.timeout(8000)});
  const page = await get('/');
  const policy = page.headers.get('content-security-policy');
  assert.match(policy, /frame-ancestors 'none'/);
  assert.match(policy, /manifest-src 'self'/);
  assert.doesNotMatch(policy.match(/script-src [^;]*/)[0], /'unsafe-inline'|'unsafe-eval'/);
  assert.match(page.headers.get('strict-transport-security'), /max-age=31536000/);
  assert.equal(page.headers.get('x-frame-options'), 'DENY');
  assert.equal(page.headers.get('x-content-type-options'), 'nosniff');
  const argentina = await get('/argentina');
  const html = await argentina.text();
  const scripts = [...html.matchAll(/<script\s*>([\s\S]*?)<\/script\s*>/gi)];
  assert.ok(scripts.length, 'Exercise the existing inline Argentina runtime.');
  for (const script of scripts) {
    const hash = createHash('sha256').update(script[1]).digest('base64');
    assert.ok(argentina.headers.get('content-security-policy').includes(`'sha256-${hash}'`));
  }
  const font = (await page.text()).match(/\/brand\/[^"\s]+\.woff2/);
  const fingerprinted = await get(font?.[0] ?? '/brand/source-sans-3-latin-400-normal.DQi5PRDE.woff2');
  assert.equal(fingerprinted.status, 200);
  assert.equal(fingerprinted.headers.get('cache-control'), 'public, max-age=31536000, immutable');
  for (const route of ['/atlas.css', '/regional-votes.json']) {
    const data = await get(route);
    assert.equal(data.status, 200);
    assert.doesNotMatch(data.headers.get('cache-control') ?? '', /immutable/);
  }
  for (const [route, status] of [['/mcp', 405], ['/index.html', 308]]) {
    const res = await get(route);
    assert.equal(res.status, status);
    assert.equal(res.headers.get('x-content-type-options'), 'nosniff');
    assert.match(res.headers.get('content-security-policy'), /frame-ancestors 'none'/);
  }
  console.log('Atlas HTML/MCP security headers and selective fingerprint caching passed.');
} finally {
  await runtime.dispose();
}
