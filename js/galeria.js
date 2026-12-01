(() => {
  const dialog = document.querySelector('#gallery-dialog');
  const dataElement = document.querySelector('#gallery-data');
  if (!dialog || !dataElement) return;
  const data = JSON.parse(dataElement.textContent);
  const buttons = [...document.querySelectorAll('[data-gallery-index]')];
  let current = 0;
  let opener;
  const visibleIndexes = () => buttons.filter((button) => !button.closest('[data-article]').hidden).map((button) => Number(button.dataset.galleryIndex));
  const show = (index) => {
    const item = data[index];
    current = index;
    document.querySelector('#gallery-image').src = item.image;
    document.querySelector('#gallery-image').alt = `Banner do trabalho ${item.title}`;
    document.querySelector('#gallery-title').textContent = item.title;
    document.querySelector('#gallery-author').textContent = item.author;
    document.querySelector('#gallery-read').href = item.href;
    const indexes = visibleIndexes();
    const position = indexes.indexOf(index);
    document.querySelector('#gallery-position').textContent = `${position + 1} de ${indexes.length} banners`;
    document.querySelector('#gallery-previous').disabled = position <= 0;
    document.querySelector('#gallery-next').disabled = position >= indexes.length - 1;
  };
  const move = (direction) => {
    const indexes = visibleIndexes();
    const next = indexes[indexes.indexOf(current) + direction];
    if (next !== undefined) show(next);
  };
  buttons.forEach((button) => button.addEventListener('click', () => {
    opener = button;
    show(Number(button.dataset.galleryIndex));
    dialog.showModal();
    document.body.classList.add('dialog-open');
    document.querySelector('#gallery-close').focus();
  }));
  document.querySelector('#gallery-close').addEventListener('click', () => dialog.close());
  dialog.addEventListener('click', (event) => { if (event.target === dialog) dialog.close(); });
  dialog.addEventListener('close', () => { document.body.classList.remove('dialog-open'); opener?.focus(); });
  document.querySelector('#gallery-previous').addEventListener('click', () => move(-1));
  document.querySelector('#gallery-next').addEventListener('click', () => move(1));
  dialog.addEventListener('keydown', (event) => {
    if (event.key === 'ArrowLeft') { event.preventDefault(); move(-1); }
    if (event.key === 'ArrowRight') { event.preventDefault(); move(1); }
  });
})();
