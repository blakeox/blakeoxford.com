(() => {
  const form = document.querySelector('.up-filter');
  if (!form) return;
  const grid = document.querySelector('#up-events').parentElement.querySelector('.up-grid');
  const archive = document.querySelector('.up-archive');
  const archiveGrid = archive.querySelector('.up-grid');
  const events = [...document.querySelectorAll('[data-event]')];
  const next = document.querySelector('[data-next-vote]');
  const today = new Intl.DateTimeFormat('sv-SE').format(new Date());
  const future = [];
  for (const event of events.sort((a,b) => a.querySelector('time').dateTime.localeCompare(b.querySelector('time').dateTime))) {
    const until = event.dataset.until;
    if (until.length === 7 ? until < today.slice(0,7) : until < today) {
      archiveGrid.prepend(event);
    } else {
      grid.append(event); future.push(event);
    }
  }
  archive.open = false;
  const lead = future.find(event => event.dataset.confidence === 'scheduled');
  if (next && lead) {
    next.href = '#' + lead.id;
    next.textContent = 'Next officially scheduled: ' + lead.querySelector('h3').textContent.split(':')[0] + ' · ' + lead.querySelector('time').textContent;
  } else if (next) next.hidden = true;
  const filters = [...form.querySelectorAll('[data-filter]')];
  function render() {
    let visible = 0;
    for (const event of future) {
      event.hidden = filters.some(input => input.value && input.value !== event.dataset[input.dataset.filter]);
      if (!event.hidden) visible++;
    }
    form.querySelector('[role=status]').textContent = visible + ' of ' + future.length + ' future dates';
    document.querySelector('.up-empty').hidden = visible > 0;
  }
  function revealHash() {
    const item = document.getElementById(location.hash.slice(1));
    if (!item?.hasAttribute('data-event')) return;
    if (archive.contains(item)) archive.open = true;
    if (item.hidden) { form.reset(); render(); }
    item.scrollIntoView({block:'start'});
  }
  form.addEventListener('change', render);
  form.addEventListener('reset', () => window.requestAnimationFrame(render));
  window.addEventListener('hashchange', revealHash);
  form.hidden = false;
  render();
  revealHash();
})();
