(() => {
  const catalogue = document.getElementById('site-messages');
  const messages = catalogue ? JSON.parse(catalogue.textContent) : {};
  window.siteText = (message, values = {}) => {
    const text = Object.hasOwn(messages, message) ? messages[message] : message;
    return text.replace(/\{(\w+)\}/g, (placeholder, key) =>
      Object.hasOwn(values, key) ? String(values[key]) : placeholder);
  };
})();
