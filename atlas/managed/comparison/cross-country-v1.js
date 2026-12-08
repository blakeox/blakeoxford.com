(() => {
  const form = document.querySelector('#cc-filter');
  if (!form) return;
  const first = form.querySelector('#cc-first');
  const second = form.querySelector('#cc-second');
  const status = form.querySelector('#cc-status');
  const cards = [...document.querySelectorAll('.cc-card[data-country]')];
  const known = new Set(cards.map(card => card.dataset.country));
  const list = cards[0]?.parentElement;
  const matrix = document.querySelector('#cc-matrix');
  const columns = [document.querySelector('#cc-column-first'), document.querySelector('#cc-column-second')];
  const matrixRows = document.querySelector('#cc-matrix-rows');
  const labels = ['Presidential election date', 'First or only round leader', 'Leader share of candidate votes',
    'Lead over second', 'Candidate votes in denominator', 'Legislative election',
    'Largest group by seats', 'Seats won in election', 'Result status'];
  function renderMatrix(selection) {
    const valid = selection.length === 2 && selection[0] !== selection[1];
    matrix.hidden = !valid;
    if (!valid) { matrixRows.replaceChildren(); return; }
    const selected = selection.map(code => cards.find(card => card.dataset.country === code));
    const values = selected.map(card => JSON.parse(card.dataset.metrics));
    selected.forEach((card, index) => { columns[index].textContent = card.querySelector('h2').textContent; });
    const rows = labels.map((label, index) => {
      const row = document.createElement('tr');
      row.setAttribute('role', 'row');
      const heading = document.createElement('th');
      heading.scope = 'row';
      heading.setAttribute('role', 'rowheader');
      heading.textContent = label;
      row.append(heading);
      values.forEach(value => { const cell = document.createElement('td'); cell.setAttribute('role', 'cell'); cell.textContent = value[index]; row.append(cell); });
      return row;
    });
    matrixRows.replaceChildren(...rows);
  }
  const params = new URLSearchParams(location.search);
  first.value = known.has(params.get('first')) ? params.get('first') : '';
  second.value = known.has(params.get('second')) ? params.get('second') : '';
  function render(updateUrl) {
    const selection = [first.value, second.value].filter(Boolean);
    const chosen = new Set(selection);
    const ordered = [...cards].sort((a, b) => {
      const rank = card => { const i = selection.indexOf(card.dataset.country); return i < 0 ? selection.length : i; };
      return rank(a) - rank(b);
    });
    if (list) ordered.forEach(card => list.append(card));
    let visible = 0;
    cards.forEach(card => {
      card.hidden = chosen.size > 0 && !chosen.has(card.dataset.country);
      if (!card.hidden) visible++;
    });
    renderMatrix(selection);
    status.textContent = first.value && first.value === second.value
      ? 'Both selections are the same. Choose a different second country to compare.'
      : chosen.size ? `Showing ${visible} ${visible === 1 ? 'country' : 'countries'}.` : `Showing all ${visible} countries.`;
    if (updateUrl) {
      const url = new URL(location.href);
      for (const [key, value] of [['first', first.value], ['second', second.value]]) {
        if (value) url.searchParams.set(key, value); else url.searchParams.delete(key);
      }
      history.replaceState(null, '', url);
    }
  }
  form.addEventListener('change', () => render(true));
  form.addEventListener('reset', event => {
    event.preventDefault();
    first.value = '';
    second.value = '';
    render(true);
  });
  form.hidden = false;
  render(false);
})();
