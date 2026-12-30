import { createRequire } from 'node:module';
import { describe, expect, it } from 'vitest';

const require = createRequire(import.meta.url);
// Resolve the same transitive SVG optimizer used by Astro's build.
const astroRequire = createRequire(require.resolve('astro/package.json'));
const { optimize } = astroRequire('svgo') as {
  optimize: (svg: string, options?: unknown) => { data: string };
};

describe('SVGO with the patched selector engine', () => {
  const source = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 100">
    <style>
      g > rect.a {fill:red}
      #b + circle {stroke:blue}
      .a[width="10"] {opacity:.5}
      g > rect:nth-child(2) {stroke-width:2}
      .item:not(.hidden){stroke:green}
    </style>
    <defs><linearGradient id="grad"><stop offset="0" stop-color="#abc"/></linearGradient></defs>
    <g><rect class="a item" id="b" width="10" height="12"/>
      <rect class="a hidden" width="20" height="10"/>
      <circle cx="50" cy="10" r="5"/></g>
    <g><circle class="item" cx="70" cy="10" r="6" fill="url(#grad)"/></g>
  </svg>`;

  it('preserves ancestor, attribute, positional, negation and sibling selector behavior', () => {
    const { data } = optimize(source, {
      plugins: [{ name: 'inlineStyles', params: { onlyMatchedOnce: false } }],
    });
    expect(data).toContain(
      'id="b" width="10" height="12" style="fill:red;opacity:.5;stroke:green"'
    );
    expect(data).toContain('class="hidden" width="20" height="10" style="fill:red;stroke-width:2"');
    expect(data).toContain('fill="url(#grad)" style="stroke:green"');
    // This adjacent selector has no match and must not be incorrectly inlined.
    expect(data).toContain('#b+circle{stroke:blue}');
  });
});
