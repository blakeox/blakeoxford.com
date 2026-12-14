import { bindings, defineConfig } from 'cf/config';

export default defineConfig({
  worker: {
    name: 'blakeoxford-voting-atlas',
    entrypoint: './worker.mjs',
    compatibilityDate: '2026-11-27',
    compatibilityFlags: ['nodejs_compat'],
    workersDev: false,
    previewUrls: false,
    domains: ['atlas.blakeoxford.com'],
    assets: {
      htmlHandling: 'drop-trailing-slash',
      notFoundHandling: '404-page',
      runWorkerFirst: ['/mcp', '/mcp/', '/index.html'],
    },
    env: {
      ASSETS: bindings.assets(),
      ATLAS_MCP_LIMIT: bindings.rateLimit({ namespace: '1499261206', simple: { limit: 120, period: 60 } }),
    },
  },
});
