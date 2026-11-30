const timeline = document.querySelector('[data-timeline-records]');
const filter = timeline?.querySelector('[data-timeline-filter]');
const category = filter?.querySelector('select');
const status = filter?.querySelector('[role="status"]');

if (timeline && filter && category && status) {
  const decades = [...timeline.querySelectorAll('[data-decade]')].map(section => ({
    section,
    records: [...section.querySelectorAll('[data-group]')],
  }));
  const decadeLinks = new Map(
    [...timeline.querySelectorAll('[data-decade-link]')].map(link => [link.dataset.decadeLink, link]),
  );
  const total = decades.reduce((sum, decade) => sum + decade.records.length, 0);

  function filterRecords() {
    let shown = 0;
    for (const { section, records } of decades) {
      let visible = 0;
      for (const record of records) {
        const match = category.value === 'all' || record.dataset.group === category.value;
        record.hidden = !match;
        if (match) visible++;
      }
      section.hidden = visible === 0;
      const link = decadeLinks.get(section.dataset.decade);
      if (link) link.hidden = section.hidden;
      shown += visible;
    }
    status.textContent = `Showing ${shown} of ${total} records.`;
  }

  category.addEventListener('change', filterRecords);
  filterRecords();
  filter.hidden = false;
}
