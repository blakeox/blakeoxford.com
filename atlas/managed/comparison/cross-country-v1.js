(() => {
  const form = document.querySelector('#cc-filter');
  if (!form) return;
  const first = form.querySelector('#cc-first');
  const second = form.querySelector('#cc-second');
  const status = form.querySelector('#cc-status');
  const cards = [...document.querySelectorAll('.cc-card[data-country]')];
  const known = new Set(cards.map(card => card.dataset.country));
  const list = cards[0]?.parentElement;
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
