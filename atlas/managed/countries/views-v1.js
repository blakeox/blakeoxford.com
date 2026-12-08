(() => {
  'use strict';
  const nav = document.querySelector('.ct-views');
  if (!nav) return;
  const baseMap = nav.querySelector('[data-country-map]');
  const baseHref = baseMap?.getAttribute('href');
  const viewLinks = [...nav.querySelectorAll('[data-country-view]')];
  const baseLinks = viewLinks.map(link => link.getAttribute('href'));
  const isElectionKey = value => /^\d{1,10}(?:-\d{2}-\d{2})?$/.test(value ?? '');
  const relative = url => url.pathname + url.search + url.hash;

  function sync() {
    const params = new URLSearchParams(location.search);
    const selected = Object.fromEntries(['pres', 'leg'].flatMap(key =>
      isElectionKey(params.get(key)) ? [[key, params.get(key)]] : []
    ));
    const profileOnly = selected.pres && [...document.querySelectorAll('.ct-result[data-map-unavailable]')]
      .some(result => result.dataset.contest === selected.pres);
    const requested = params.get('map');
    // Never build a cross-origin navigation URL from user-provided query text.
    const mode = requested === 'pres' || requested === 'leg'
      ? requested : selected.pres ? 'pres' : selected.leg ? 'leg' : baseMap?.dataset.mapMode;
    for (const [i, link] of viewLinks.entries()) {
      const destination = new URL(baseLinks[i], location.origin);
      for (const [key, election] of Object.entries(selected)) {
        if (key === 'pres' && profileOnly && link.dataset.countryView !== 'results') continue;
        destination.searchParams.set(key, election);
      }
      if (requested === 'pres' || requested === 'leg') destination.searchParams.set('map', requested);
      if (link.dataset.countryView === 'results' && (selected.pres || selected.leg)) {
        destination.hash = mode === 'leg' ? 'districts' : 'presidential';
      }
      link.href = relative(destination);
    }
    if (!baseMap || !baseHref) return;
    if (!selected[mode] || (mode === 'pres' && profileOnly)) { baseMap.href = baseHref; return; }
    const map = new URL(baseHref, location.origin);
    map.searchParams.set('view', mode);
    map.searchParams.set('election', selected[mode]);
    map.hash = mode === 'leg' ? 'districts' : 'details';
    baseMap.href = relative(map);
  }

  document.querySelectorAll('[data-country-control]').forEach(select => {
    select.addEventListener('change', () => {
      const view = select.dataset.countryControl;
      if (view !== 'pres' && view !== 'leg') return;
      // profile-v1.js has already validated and written the option.
      const url = new URL(location.href);
      url.searchParams.set('map', view);
      history.replaceState(null, '', url);
      sync();
    });
  });
  addEventListener('popstate', sync);
  sync();
})();
