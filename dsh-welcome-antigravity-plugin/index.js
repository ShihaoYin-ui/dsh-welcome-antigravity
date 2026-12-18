const INTRO_ATTR = 'data-dsh-welcome-intro';

const INTRO_CSS = `
html[data-dsh-welcome-intro] {
  background: #030a1c !important;
  --dsw-specific-sidebar-fill: rgba(0, 0, 0, 0) !important;
  --dsw-alias-label-primary: rgba(0, 0, 0, 0) !important;
}
html[data-dsh-welcome-intro][data-dsh-welcome-theme="light"] {
  background: #eef3ff !important;
}
html[data-dsh-welcome-intro] body {
  background: transparent !important;
  /* The Windows caption probe reads these from a child of body. Theme rules may
     declare them on body, so overriding only html is not enough. */
  --dsw-specific-sidebar-fill: rgba(0, 0, 0, 0) !important;
  --dsw-alias-label-primary: rgba(0, 0, 0, 0) !important;
}
html[data-dsh-welcome-intro] [data-dsh-boot],
html[data-dsh-welcome-intro] [data-windows-menu] {
  display: none !important;
  visibility: hidden !important;
}
`;

const EARLY_JS = `(() => {
  const root = document.documentElement;
  let theme = 'dark';
  try {
    theme = localStorage.getItem('dsh-welcome-antigravity.theme') === 'light' ? 'light' : 'dark';
  } catch (err) {}
  root.setAttribute('data-dsh-welcome-intro', '');
  root.setAttribute('data-dsh-welcome-theme', theme);
})();`;

export function apply(ctx) {
  ctx.on('webserver/index-inject', (table) => {
    table.push({ kind: 'style', text: INTRO_CSS });
    table.push({ kind: 'script', placement: 'head', text: EARLY_JS });
  });
}
