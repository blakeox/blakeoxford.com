import { atlasMcp } from '../mcp/server.mjs';

const dataFiles = new Set([
  'regional-votes.json', 'regional-context.json', 'south-data.json',
  'context-data.json', 'results.csv', 'local/index.json', 'compare-argentina.json',
]);

function secure(response) {
  const headers = new globalThis.Headers(response.headers);
  headers.set('X-Content-Type-Options', 'nosniff');
  headers.set('X-Frame-Options', 'DENY');
  headers.set('Strict-Transport-Security', 'max-age=31536000');
  headers.set('Referrer-Policy', 'strict-origin-when-cross-origin');
  headers.set('Content-Security-Policy', "default-src 'none'; frame-ancestors 'none'; base-uri 'none'");
  return new Response(response.body, {status: response.status, statusText: response.statusText, headers});
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === '/index.html' && (request.method === 'GET' || request.method === 'HEAD')) {
      url.pathname = '/argentina';
      return secure(Response.redirect(url, 308));
    }
    if (url.pathname !== '/mcp' && url.pathname !== '/mcp/') return secure(new Response('Not found', {status: 404}));
    const client = request.headers.get('CF-Connecting-IP')?.trim() || 'unresolved';
    return secure(await atlasMcp(request, async (file, asText = false) => {
      // Permit only the known Atlas datasets, never an arbitrary URL or private object.
      if (!dataFiles.has(file) && !/^local\/(?:[1-9]|1[0-9]|2[0-4])\.json$/.test(file)) {
        throw new Error('Unknown Atlas dataset');
      }
      const data = await env.ASSETS.fetch(new Request(new URL('/'+file, url.origin)));
      if (!data.ok) throw new Error('Atlas asset unavailable');
      return asText ? data.text() : data.json();
    }, () => env.ATLAS_MCP_LIMIT.limit({key: client})));
  },
};
