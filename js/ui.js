(() => {
  const normalize = (value) => value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim();
  const themeButton = document.querySelector('#theme-toggle');
  const applyTheme = (theme) => {
    document.documentElement.dataset.theme = theme;
    themeButton?.setAttribute('aria-pressed', String(theme === 'dark'));
    themeButton?.setAttribute('aria-label', theme === 'dark' ? 'Ativar tema claro' : 'Ativar tema escuro');
  };
  try { applyTheme(localStorage.getItem('theme') === 'dark' ? 'dark' : 'light'); } catch { applyTheme('light'); }
  themeButton?.addEventListener('click', () => {
    const theme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
    applyTheme(theme);
    try { localStorage.setItem('theme', theme); } catch { /* Reading remains available without storage. */ }
  });
  const cards = [...document.querySelectorAll('[data-article]')];
  const search = document.querySelector('#article-search');
  const stage = document.querySelector('#article-stage');
  const filterButtons = [...document.querySelectorAll('[data-filter]')];
  if (search && stage && cards.length) {
    let activeTheme = '';
    const count = document.querySelector('#results-count');
    const clear = document.querySelector('#clear-filters');
    const empty = document.querySelector('#no-results');
    const render = (updateUrl = true) => {
      const terms = normalize(search.value).split(/\s+/).filter(Boolean);
      let total = 0;
      cards.forEach((card) => {
        const match = terms.every((term) => card.dataset.search.includes(term)) && (!activeTheme || card.dataset.themeFilter === activeTheme) && (!stage.value || card.dataset.stage === stage.value);
        card.hidden = !match;
        if (match) total += 1;
      });
      filterButtons.forEach((button) => {
        const active = button.dataset.filter === activeTheme;
        button.classList.toggle('active', active);
        button.setAttribute('aria-pressed', String(active));
      });
      count.textContent = total === cards.length ? `${total} trabalhos` : `${total} de ${cards.length} trabalhos`;
      empty.hidden = total > 0;
      clear.hidden = !(search.value || stage.value || activeTheme);
      if (updateUrl) {
        const url = new URL(location.href);
        for (const [key, value] of [['busca', search.value.trim()], ['tema', activeTheme], ['etapa', stage.value]]) {
          if (value) url.searchParams.set(key, value); else url.searchParams.delete(key);
        }
        history.replaceState(null, '', url);
      }
      document.dispatchEvent(new CustomEvent('catalog-filtered'));
    };
    const readUrl = () => {
      const params = new URLSearchParams(location.search);
      search.value = params.get('busca') || '';
      const theme = params.get('tema') || '';
      activeTheme = filterButtons.some((button) => button.dataset.filter === theme) ? theme : '';
      stage.value = params.get('etapa') || '';
      render(false);
    };
    const reset = () => { search.value = ''; stage.value = ''; activeTheme = ''; render(); };
    search.addEventListener('input', () => render());
    stage.addEventListener('change', () => render());
    filterButtons.forEach((button) => button.addEventListener('click', () => { activeTheme = button.dataset.filter; render(); }));
    clear.addEventListener('click', reset);
    document.querySelectorAll('[data-reset-filters]').forEach((button) => button.addEventListener('click', reset));
    window.addEventListener('popstate', readUrl);
    readUrl();
  }
  document.querySelectorAll('.pdf-reader').forEach((reader) => reader.addEventListener('toggle', () => {
    const frame = reader.querySelector('[data-pdf-src]');
    if (reader.open && !frame.getAttribute('src')) frame.src = frame.dataset.pdfSrc;
  }));
  document.querySelector('[data-share]')?.addEventListener('click', async () => {
    const status = document.querySelector('.share-status');
    try { await navigator.clipboard.writeText(location.href); status.textContent = 'Link copiado para compartilhar.'; }
    catch { status.textContent = 'Para compartilhar, copie o endereço desta página no navegador.'; }
  });
})();
