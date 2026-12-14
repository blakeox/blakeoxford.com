import assert from 'node:assert/strict';
import { atlasMcp } from './server.mjs';

const origin = 'https://atlas.blakeoxford.com';
const request = (method, body) => new globalThis.Request(origin + '/mcp', {
  method,
  ...(body === undefined ? {} : {body}),
  headers: {'content-type': 'application/json', origin},
});
const forbidLoad = () => { throw Error('Limiter should return before accessing data'); };
let checks = 0;
const denied = async () => { checks++; return {success: false}; };
const post = () => request('POST', '{}');

const limited = await atlasMcp(post(), forbidLoad, denied);
assert.equal(limited.status, 429);
assert.equal(limited.headers.get('retry-after'), '60');
assert.equal(limited.headers.get('cache-control'), 'no-store');
assert.equal(limited.headers.get('access-control-allow-origin'), origin);
assert.equal((await limited.json()).error.code, -32000);
assert.equal(checks, 1);
assert.equal((await atlasMcp(request('OPTIONS'), forbidLoad, denied)).status, 204);
assert.equal((await atlasMcp(request('GET'), forbidLoad, denied)).status, 405);
assert.equal(checks, 1);
const unavailable = await atlasMcp(post(), forbidLoad, async () => { throw Error('Unavailable'); });
assert.equal(unavailable.status, 503);
assert.equal(unavailable.headers.get('retry-after'), '60');
const validBudget = await atlasMcp(request('POST', '{'), forbidLoad, async () => ({success: true}));
assert.equal(validBudget.status, 400);
console.log('Atlas MCP limit response, retry, and method isolation passed.');
