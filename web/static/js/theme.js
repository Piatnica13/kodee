(() => {
  const root = document.documentElement;
  const button = document.getElementById('switchTheme');
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  const transitions = new WeakMap();

  function setIcon(image, directory, animate) {
    const source = `/static/icon/${directory}/${image.dataset.icon}`;
    const previous = transitions.get(image);
    const opacity = animate ? Number(getComputedStyle(image).opacity) : 1;
    previous?.cancel();

    if (!animate || !image.animate) {
      image.setAttribute('src', source);
      return;
    }

    const restingOpacity = Number(getComputedStyle(image).opacity);
    if (image.getAttribute('src') === source) {
      if (previous) {
        transitions.set(image, image.animate([{opacity}, {opacity: restingOpacity}], 160));
      }
      return;
    }

    const fade = image.animate([{opacity}, {opacity: 0}], {
      duration: 160, easing: 'ease-in-out', fill: 'forwards',
    });
    transitions.set(image, fade);

    const replacement = new Image();
    replacement.src = source;
    const loaded = replacement.decode().then(() => true, () => false);
    Promise.all([fade.finished, loaded]).then(([, ready]) => {
      if (transitions.get(image) !== fade) return;
      if (ready) image.setAttribute('src', source);
      fade.cancel();
      transitions.set(image, image.animate([{opacity: 0}, {opacity: restingOpacity}], {
        duration: 180, easing: 'ease-in-out',
      }));
    }, () => {
      // A newer theme change canceled this fade.
    });
  }

  function applyTheme(theme, animate = false) {
    root.dataset.theme = theme;
    if (button) button.setAttribute('aria-pressed', String(theme === 'dark'));
    const directory = theme === 'dark' ? 'white' : 'black';
    document.querySelectorAll('img[data-icon]').forEach(image => setIcon(image, directory, animate));
  }

  applyTheme(root.dataset.theme || 'light');
  if (!button) return;
  button.hidden = false;
  button.addEventListener('click', () => {
    const theme = root.dataset.theme === 'dark' ? 'light' : 'dark';
    root.classList.add('theme-transition');
    applyTheme(theme, !reducedMotion.matches);
    try {
      localStorage.setItem('theme', theme);
    } catch {
      // A blocked storage preference still works on this page.
    }
  });
})();
