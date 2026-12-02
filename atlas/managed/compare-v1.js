'use strict';
async function enableComparison() {
  const controls = document.querySelector('.cmp-controls');
  if (!controls || controls.hasAttribute('data-mx-controls')) return;
  const metric = document.querySelector('#cmp-metric');
  const district = document.querySelector('#cmp-district');
  const copy = document.querySelector('#cmp-copy');
  const status = document.querySelector('#cmp-status');
  const caption = document.querySelector('#cmp-caption');
  const jump = document.querySelector('#cmp-jump');
  const sort = document.querySelector('#cmp-sort');
  const sortHeading = sort.closest('th');
  const table = document.querySelector('.cmp-table tbody');
  const tableRows = [...table.rows];
  let order = '';
  const heading = document.querySelector('#cmp-map-heading');
  const anchors = [...document.querySelectorAll('[data-district]')];
  const panels = [...document.querySelectorAll('.cmp-district')];
  const res = await fetch('/compare-argentina.json');
  if (!res.ok) return;
  const data = await res.json();
  const byId = new Map(data.districts.map((row) => [row.id, row]));
  const signed = (value) => Math.abs(value) < 0.005 ? '0.00 pp' : `${value > 0 ? '+' : ''}${value.toFixed(2)} pp`;
  const map = heading.closest('.cmp-map');
  const key = [...map.querySelectorAll('.cmp-key li')];
  const turnoutLegend = key.map((li) => li.textContent);
  const shareLegend = ['Below −25', '−25 to below −20', '−20 to below −15', '−15 to below −10', '−10 and above'];
  const band = (v, m) => m === 'juntos' ?
    (v < -25 ? 'down2' : v < -20 ? 'down1' : v < -15 ? 'flat' : v < -10 ? 'up1' : 'up2') :
    (v < -5 ? 'down2' : v < -1 ? 'down1' : v <= 1 ? 'flat' : v <= 5 ? 'up1' : 'up2');
  function draw() {
    const m = metric.value;
    map.dataset.measure = m;
    key.forEach((li, i) => { li.textContent = (m === 'juntos' ? shareLegend : turnoutLegend)[i]; });
    caption.textContent = data.metrics[m];
    heading.textContent = m === 'turnout' ? 'Turnout change' : 'Juntos por el Cambio vote-share change';
    for (const a of anchors) {
      const row = byId.get(a.dataset.district);
      const v = row.metrics[m];
      const selected = district.value === row.id;
      const path = a.querySelector('path');
      if (selected) a.setAttribute('aria-current', 'true');
      else a.removeAttribute('aria-current');
      if (path) {
        path.setAttribute('class', band(v.changePp, m));
        a.setAttribute('aria-label', `${row.name}: ${signed(v.changePp)}`);
        a.querySelector('title').textContent = `${row.name}: ${signed(v.changePp)}`;
      } else {
        const cells = a.closest('tr').cells;
        cells[1].textContent = `${v['2019'].toFixed(2)}%`;
        cells[2].textContent = `${v['2023'].toFixed(2)}%`;
        cells[3].textContent = signed(v.changePp);
      }
    }
    const compare = (a, b) => {
      const value = (tr) => byId.get(tr.querySelector('[data-district]').dataset.district).metrics[m].changePp;
      return (value(a) - value(b)) * (order === 'desc' ? -1 : 1) || tableRows.indexOf(a) - tableRows.indexOf(b);
    };
    const sorted = order ? [...tableRows].sort(compare) : tableRows;
    for (const tr of sorted) table.append(tr);
    if (order) sortHeading.setAttribute('aria-sort', order === 'desc' ? 'descending' : 'ascending');
    else sortHeading.removeAttribute('aria-sort');
    sort.setAttribute('aria-label', order === 'desc' ? 'Sort by largest decrease' : 'Sort by largest increase');
    sort.textContent = order === 'desc' ? 'Change ↓' : order === 'asc' ? 'Change ↑' : 'Change';
    jump.hidden = !district.value;
    for (const panel of panels) panel.hidden = panel.id !== `district-${district.value}`;
  }
  function readUrl() {
    const url = new URL(location.href);
    const m = url.searchParams.get('metric');
    const id = url.searchParams.get('district') || url.hash.slice(10);
    metric.value = Object.hasOwn(data.metrics, m) ? m : 'turnout';
    district.value = byId.has(id) ? id : '';
    const requestedOrder = url.searchParams.get('sort');
    order = requestedOrder === 'asc' || requestedOrder === 'desc' ? requestedOrder : '';
    draw();
  }
  function writeUrl() {
    const params = new URLSearchParams(location.search);
    for (const owned of ['metric', 'sort', 'district']) params.delete(owned);
    if (metric.value !== 'turnout') params.set('metric', metric.value);
    if (order) params.set('sort', order);
    if (district.value) params.set('district', district.value);
    history.replaceState(null, '', location.pathname + (params.size ? `?${params}` : ''));
    draw();
  }
  sort.addEventListener('click', () => {
    order = order === 'desc' ? 'asc' : 'desc';
    writeUrl();
    sort.focus();
  });
  jump.addEventListener('click', (e) => {
    e.preventDefault();
    document.querySelector(`#district-${district.value} h2`)?.focus();
  });
  metric.addEventListener('change', writeUrl);
  district.addEventListener('change', writeUrl);
  for (const a of anchors) {
    a.addEventListener('click', (e) => {
      if (e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
      e.preventDefault();
      district.value = a.dataset.district;
      writeUrl();
      document.querySelector(`#district-${district.value} h2`)?.focus();
    });
  }
  window.addEventListener('popstate', readUrl);
  copy.addEventListener('click', async () => {
    try {
      await window.navigator.clipboard.writeText(location.href);
      status.textContent = 'View link copied.';
    } catch {
      status.textContent = 'Copy the address from your browser to share this view.';
    }
  });
  copy.hidden = !window.navigator.clipboard;
  readUrl();
  controls.hidden = false;
  sortHeading.querySelector('span').hidden = true;
  sort.hidden = false;
}
enableComparison().catch(() => { /* The static turnout map and all district results remain available. */ });

function enableMexicoComparison() {
  const controls = document.querySelector('[data-mx-controls]');
  if (!controls) return;
  const select = controls.querySelector('#mx-entity');
  const jumps = [...controls.querySelectorAll('[data-mx-jump]')];
  function selectFromHash() {
    const value = /^#district-(\d+)$/.exec(location.hash)?.[1] || '';
    select.value = jumps.some((link) => link.dataset.mxJump === value) ? value : '';
    synchronizeJump();
  }
  function synchronizeJump() {
    for (const link of jumps) link.hidden = link.dataset.mxJump !== select.value;
  }
  select.addEventListener('change', synchronizeJump);
  window.addEventListener('hashchange', selectFromHash);
  for (const link of jumps) {
    link.addEventListener('click', (event) => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      const heading = document.getElementById(link.hash.slice(1))?.querySelector('h2');
      if (!heading) return;
      const repeatJump = location.hash === link.hash;
      if (repeatJump) event.preventDefault();
      window.requestAnimationFrame(() => {
        if (repeatJump) heading.scrollIntoView({ block: 'start' });
        heading.focus({ preventScroll: true });
      });
    });
  }
  selectFromHash();
  controls.hidden = false;
  for (const button of document.querySelectorAll('[data-mx-sort]')) {
    const heading = button.closest('th');
    const tbody = button.closest('table').tBodies[0];
    button.addEventListener('click', () => {
      const ascending = heading.getAttribute('aria-sort') === 'descending';
      [...tbody.rows].sort((a, b) => (Number(a.dataset.mxChange) - Number(b.dataset.mxChange)) *
        (ascending ? 1 : -1) || a.rowIndex - b.rowIndex).forEach((row) => tbody.append(row));
      heading.setAttribute('aria-sort', ascending ? 'ascending' : 'descending');
      button.textContent = ascending ? 'Change ↑' : 'Change ↓';
      button.focus();
    });
    heading.querySelector('span').hidden = true;
    button.hidden = false;
  }
}
enableMexicoComparison();
