(() => {
  const track = document.querySelector('.examples-track');
  const cards = [...track.querySelectorAll('.example-card')];
  const controls = document.querySelector('.gallery-controls');
  const position = controls.querySelector('.gallery-position');
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
  let index = 0;
  let programmatic = false;
  let scrollTimer;
  controls.hidden = false;

  function lastPosition() {
    const max = track.scrollWidth - track.clientWidth;
    const last = cards.findIndex(card => card.offsetLeft - cards[0].offsetLeft >= max - 1);
    return last < 0 ? cards.length - 1 : last;
  }

  function updateControls() {
    position.textContent = `${index + 1} / ${lastPosition() + 1}`;
  }
  function go(next) {
    const count = lastPosition() + 1;
    index = (next + count) % count;
    programmatic = true;
    track.scrollTo({left: cards[index].offsetLeft - cards[0].offsetLeft, behavior: reduced.matches ? 'auto' : 'smooth'});
    updateControls();
    clearTimeout(scrollTimer);
    scrollTimer = setTimeout(() => { programmatic = false; }, 600);
  }
  controls.querySelector('.gallery-prev').addEventListener('click', () => go(index - 1));
  controls.querySelector('.gallery-next').addEventListener('click', () => go(index + 1));
  track.addEventListener('pointerdown', () => { programmatic = false; });
  track.addEventListener('keydown', event => {
    if (event.key === 'ArrowRight' || event.key === 'ArrowLeft') { event.preventDefault(); go(index + (event.key === 'ArrowRight' ? 1 : -1)); }
  });
  track.addEventListener('scroll', () => {
    if (programmatic) return;
    const offset = track.scrollLeft;
    index = cards.reduce((best, card, i) => Math.abs(card.offsetLeft - cards[0].offsetLeft - offset) < Math.abs(cards[best].offsetLeft - cards[0].offsetLeft - offset) ? i : best, 0);
    updateControls();
  }, {passive: true});
  window.addEventListener('resize', () => { index = Math.min(index, lastPosition()); updateControls(); });
  updateControls();

  const dialog = document.querySelector('#example-dialog');
  const dialogImage = dialog.querySelector('img');
  document.querySelectorAll('.example-zoom').forEach(button => {
    const image = button.querySelector('img');
    function showPlaceholder() { button.hidden = true; button.style.display = 'none'; button.previousElementSibling.removeAttribute('aria-hidden'); }
    image.addEventListener('error', showPlaceholder);
    if (image.complete && !image.naturalWidth) showPlaceholder();
    button.addEventListener('click', () => { dialogImage.src = image.currentSrc; dialogImage.alt = image.alt; dialog.showModal(); });
  });
  dialog.querySelector('.example-dialog-close').addEventListener('click', () => dialog.close());
  dialog.addEventListener('click', event => { if (event.target === dialog) dialog.close(); });
})();
