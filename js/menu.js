(() => {
  const toggle = document.querySelector('#menu-toggle');
  const menu = document.querySelector('#menu');
  if (!toggle || !menu) return;
  const close = () => { toggle.setAttribute('aria-expanded', 'false'); menu.classList.remove('open'); };
  toggle.addEventListener('click', () => {
    const open = toggle.getAttribute('aria-expanded') !== 'true';
    toggle.setAttribute('aria-expanded', String(open));
    menu.classList.toggle('open', open);
  });
  document.addEventListener('keydown', (event) => { if (event.key === 'Escape' && menu.classList.contains('open')) { close(); toggle.focus(); } });
  menu.querySelectorAll('a').forEach((link) => link.addEventListener('click', close));
})();
