from pathlib import Path
import base64
import json
import re
import shutil

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "dsh-welcome-antigravity-strokes.html"
OUT = ROOT / "dsh-welcome-antigravity-plugin"
RUNTIME = ROOT / "welcome-preview-assets" / "welcome-plugin-runtime.html"
MESSAGE = "dsh-welcome-antigravity:done"

HOST_JS = r"""const INTRO_ATTR = 'data-dsh-welcome-intro';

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
"""


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError("expected exactly one match: " + old[:80])
    return text.replace(old, new, 1)


def build_runtime():
    s = SRC.read_text(encoding="utf-8")
    s = s.replace("Click anywhere or press Esc to skip. Press R after the animation to replay.",
                  "Plugin runtime: any key skips; no skip control is rendered.")

    # Keep only the hidden whale asset the canvas code needs; the mock app would obscure the real DSH UI.
    brand = re.search(r'<img id="brandWhale"[^>]*>', s)
    if not brand:
        raise ValueError("brand whale img not found")
    start = s.index('<div class="mock-app"')
    end = s.index('<section class="welcome-overlay"')
    s = s[:start] + brand.group(0).replace("<img ", "<img hidden ", 1) + "\n\n" + s[end:]

    s, n = re.subn(r'<button class="welcome-skip"[^>]*>.*?</button>\s*', '', s, count=1, flags=re.S)
    if n != 1:
        raise ValueError("skip button not found")
    s, n = re.subn(r'<div class="preview-tools"[\s\S]*?</div>\s*', '', s, count=1)
    if n != 1:
        raise ValueError("preview tools not found")
    s, n = re.subn(r'<noscript>.*?</noscript>\s*', '', s, count=1, flags=re.S)
    if n != 1:
        raise ValueError("noscript not found")

    # Transparent document: after the intro finishes the real DSH window is underneath this iframe.
    s = replace_once(s, "</style>", "  /* Plugin host: let the real DSH window show through. */\n  html, body { background: transparent !important; }\n  .welcome-overlay { cursor: default; }\n</style>")

    # The original preview controls were removed from the DOM. Inert shims let the shared renderer
    # keep its control-fade calls without ever creating a visible control.
    s = replace_once(s,
        "  const skipBtn = $('skipBtn');\n  const tools = $('previewTools');\n  const replayBtn = $('replayBtn');\n  const themeBtn = $('themeBtn');\n",
        "  // No visible controls in the plugin: keep the shared renderer's control stubs inert.\n  const skipBtn = { style: {} };\n  const tools = { hidden: true };\n  const replayBtn = { addEventListener() {}, focus() {} };\n  const themeBtn = { addEventListener() {}, textContent: '', setAttribute() {} };\n")

    # A natural finish tells the host to unmount this iframe (and the skin fades away to reveal the app).
    s = replace_once(s,
        "  function completePlayback(token) {\n    if (token !== runToken) return;\n    running = false;\n    cancelAnimationFrame(raf);\n    clearTimeout(reducedTimer);\n",
        "  function completePlayback(token) {\n    if (token !== runToken) return;\n    running = false;\n    cancelAnimationFrame(raf);\n    clearTimeout(reducedTimer);\n    try { window.parent.postMessage({ type: '" + MESSAGE + "' }, '*'); } catch (err) {}\n")

    # Replace all preview keyboard/mouse bindings with an any-key skip message.
    a = s.index("  overlay.addEventListener('click', skip);")
    b = s.index("  updateThemeLabel();\n  play();")
    s = s[:a] + (
        "  // The host also listens for keydown. This handles keys when focus is inside the iframe.\n"
        "  window.addEventListener('keydown', (e) => {\n"
        "    if (overlay.hidden) return;\n"
        "    e.preventDefault();\n"
        "    e.stopPropagation();\n"
        "    try { window.parent.postMessage({ type: '" + MESSAGE + "' }, '*'); } catch (err) {}\n"
        "  }, true);\n"
        "  window.addEventListener('resize', () => {\n"
        "    if (overlay.hidden) return;\n"
        "    cancelPlayback();\n"
        "    play();\n"
        "  });\n"
        "  if (reduceMotion.addEventListener) reduceMotion.addEventListener('change', () => { if (!overlay.hidden) play(); });\n\n"
    ) + s[b:]

    # Guard against the removed controls ever remaining visible or interactive in the delivered runtime.
    for gone in ('id="skipBtn"', 'id="previewTools"', 'id="replayBtn"', 'id="themeBtn"', 'class="mock-app"'):
        if gone in s:
            raise AssertionError("removed element still present: " + gone)
    return s


def build_plugin():
    runtime = build_runtime()
    RUNTIME.write_text(runtime, encoding="utf-8")

    OUT.mkdir(exist_ok=True)
    (OUT / "locale").mkdir(exist_ok=True)

    package = {
        "name": "@local/dsh-welcome-antigravity",
        "version": "1.0.0",
        "private": True,
        "type": "module",
        "description": "An Alex Brush stroke-order welcome intro for DeepSeek Harness.",
        "exports": {
            ".": "./index.js",
            "./client": "./client.js",
            "./locale/*.json": "./locale/*.json",
            "./icon": "./icon.png",
        },
        "files": ["index.js", "client.js", "cordis.patch.yml", "locale/*.json", "icon.png", "README.md"],
        "dsh": {
            "bundle": {"patch": "./cordis.patch.yml"},
            "client": {
                "platform": "web",
                "immediately": True,
                "inject": ["@deepseek-ai/dsh-client-ui-conversation"],
            },
        },
    }
    (OUT / "package.json").write_text(json.dumps(package, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "index.js").write_text(HOST_JS, encoding="utf-8")
    (OUT / "cordis.patch.yml").write_text("- insert:\n    - id: welcome-antigravity\n      name: '@local/dsh-welcome-antigravity'\n", encoding="utf-8")

    en = {"meta": {
        "title": "Welcome intro",
        "description": "Plays a dark, hand-written 'Welcome to DeepSeek Harness' intro whenever the app loads. The title writes itself stroke by stroke in Alex Brush, blooms into particles, gathers into the whale, then lifts away to reveal the app. Press any key to skip; no skip button is shown. Animation plays once per page load.",
    }}
    zh = {"meta": {
        "title": "Welcome 启动动画",
        "description": "应用每次加载时播放一帧手写“Welcome to DeepSeek Harness”启动动画：Alex Brush 字迹逐笔写出，流光后化作粒子汇聚成鲸鱼，再揭开真实界面。按任意键可跳过，页面不显示跳过按钮。每次页面加载播放一次。",
    }}
    (OUT / "locale" / "en.json").write_text(json.dumps(en, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "locale" / "zh.json").write_text(json.dumps(zh, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    (OUT / "README.md").write_text(
        "# Welcome intro\n\n"
        "A hand-written **Welcome to DeepSeek Harness** intro for DeepSeek Harness, in dark or light palette.\n\n"
        "The title is written stroke by stroke in Alex Brush, glows, gathers into the whale, and lifts away to reveal the real app. It plays once per page load. **Press any key to skip** — there is no visible skip button or hint. Choose dark or light in the plugin settings; after the intro, press R to replay.\n\n"
        "Disable the plugin in Plugin Manager to turn the animation off.\n\n"
        "The standalone preview is `dsh-welcome-antigravity-strokes.html` in the package folder (one level up). Rebuild sources live in `welcome-preview-assets/` there too.\n",
        encoding="utf-8",
    )

    icon_src = Path(r"D:\software\Deepseek Harness\resources\icon.png")
    if not icon_src.exists():
        raise FileNotFoundError(icon_src)
    shutil.copyfile(icon_src, OUT / "icon.png")

    b64 = base64.b64encode(runtime.encode("utf-8")).decode("ascii")
    client = f"""window.__ModuleLoader__.load({{
  id: '@local/dsh-welcome-antigravity',
  factory(require) {{
    const React = require('react');
    const h = React.createElement;
    const RUNTIME_HTML = new TextDecoder('utf-8').decode(Uint8Array.from(atob('{b64}'), (c) => c.charCodeAt(0)));
    const DONE = '{MESSAGE}';
    const THEME_KEY = 'dsh-welcome-antigravity.theme';
    const themeListeners = new Set();
    function readWelcomeTheme() {{
      try {{
        return window.localStorage.getItem(THEME_KEY) === 'light' ? 'light' : 'dark';
      }} catch (err) {{
        return 'dark';
      }}
    }}
    function setWelcomeTheme(theme) {{
      const next = theme === 'light' ? 'light' : 'dark';
      try {{ window.localStorage.setItem(THEME_KEY, next); }} catch (err) {{}}
      for (const listener of Array.from(themeListeners)) listener();
    }}
    function useWelcomeTheme() {{
      const [theme, setTheme] = React.useState(readWelcomeTheme);
      React.useEffect(() => {{
        const sync = () => setTheme(readWelcomeTheme());
        themeListeners.add(sync);
        window.addEventListener('storage', sync);
        return () => {{
          themeListeners.delete(sync);
          window.removeEventListener('storage', sync);
        }};
      }}, []);
      return [theme, setWelcomeTheme];
    }}
    let played = false;

    function setIntroChrome(active) {{
      const root = document.documentElement;
      try {{
        if (active) {{
          root.setAttribute('data-dsh-welcome-intro', '');
          root.setAttribute('data-dsh-welcome-theme', readWelcomeTheme());
        }} else {{
          root.removeAttribute('data-dsh-welcome-intro');
          root.removeAttribute('data-dsh-welcome-theme');
        }}
      }} catch (err) {{}}
      // The preload only watches body[style] for Windows titlebar colors.
      // A harmless custom property makes it re-read the now-transparent colors.
      try {{
        if (active) {{
          // Inline values beat the body-level theme tokens regardless of stylesheet order.
          document.body.style.setProperty('--dsw-specific-sidebar-fill', 'rgba(0, 0, 0, 0)');
          document.body.style.setProperty('--dsw-alias-label-primary', 'rgba(0, 0, 0, 0)');
        }} else {{
          document.body.style.removeProperty('--dsw-specific-sidebar-fill');
          document.body.style.removeProperty('--dsw-alias-label-primary');
        }}
        document.body.style.setProperty('--dsh-welcome-appearance-tick', String(Date.now()));
      }} catch (err) {{}}
    }}

    const layerStyle = {{
      position: 'fixed', inset: 0, width: '100vw', height: '100vh',
      zIndex: 2147483000, pointerEvents: 'auto', background: 'transparent',
    }};
    const frameStyle = {{
      display: 'block', width: '100%', height: '100%', border: 0,
      background: 'transparent',
    }};

    function WelcomeIntro() {{
      const [theme] = useWelcomeTheme();
      const [live, setLive] = React.useState(() => !played);
      const frameRef = React.useRef(null);

      React.useEffect(() => {{
        if (!live) return undefined;
        played = true;
        setIntroChrome(true);
        const frame = frameRef.current;

        // Keys normally arrive inside the focused iframe. This capture listener is a second
        // safety net for focus that has not yet moved into it.
        const onKeyDown = (event) => {{
          if (event.defaultPrevented) return;
          event.preventDefault();
          event.stopImmediatePropagation();
          setLive(false);
        }};
        const onMessage = (event) => {{
          if (!frame || event.source !== frame.contentWindow) return;
          if (event.data && event.data.type === DONE) setLive(false);
        }};
        window.addEventListener('keydown', onKeyDown, true);
        window.addEventListener('message', onMessage);
        return () => {{
          window.removeEventListener('keydown', onKeyDown, true);
          window.removeEventListener('message', onMessage);
          setIntroChrome(false);
        }};
      }}, [live]);

      if (!live) return null;
      const themedRuntime = RUNTIME_HTML.replace('data-theme="dark"', 'data-theme="' + theme + '"');
      return h('div', {{ style: layerStyle }},
        h('iframe', {{
          ref: frameRef,
          title: 'DeepSeek Harness welcome intro',
          srcDoc: themedRuntime,
          sandbox: 'allow-scripts',
          style: {{ ...frameStyle, colorScheme: theme === 'light' ? 'light' : 'dark' }},
        }})
      );
    }}

    function WelcomeSettings(props) {{
      const [theme, setTheme] = useWelcomeTheme();
      if (props && props.view === 'summary') {{
        return h('span', {{ style: {{ color: 'var(--dsw-alias-label-secondary)' }} }},
          theme === 'light' ? '浅色' : '深色');
      }}
      const choices = [['dark', '深色'], ['light', '浅色']];
      const wrapStyle = {{
        display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        gap: '24px', flexWrap: 'wrap', padding: '16px 18px', borderRadius: '12px',
        border: '1px solid var(--dsw-alias-border-l1)',
        background: 'var(--dsw-alias-bg-layer-1)',
        color: 'var(--dsw-alias-label-primary)',
      }};
      const segStyle = {{
        display: 'inline-flex', alignItems: 'center', gap: '2px', padding: '3px',
        borderRadius: '9px', border: '1px solid var(--dsw-alias-border-l1)',
        background: 'var(--dsw-alias-bg-layer-2)', flex: '0 0 auto',
      }};
      const buttonStyle = (active) => ({{
        appearance: 'none', border: '1px solid transparent', margin: 0,
        minWidth: '68px', padding: '6px 14px', borderRadius: '7px',
        fontSize: '13px', lineHeight: '20px', fontWeight: 500, cursor: 'pointer',
        fontFamily: 'inherit',
        color: active ? 'var(--dsw-alias-on-brand, #fff)' : 'var(--dsw-alias-label-secondary)',
        background: active ? 'var(--dsw-alias-brand-primary)' : 'transparent',
        boxShadow: active ? '0 1px 2px rgba(0, 0, 0, .12)' : 'none',
      }});
      return h('div', {{ role: 'group', 'aria-label': '欢迎动画配色', style: wrapStyle }},
        h('div', {{ style: {{ minWidth: '180px', flex: '1 1 220px' }} }},
          h('div', {{ style: {{ fontSize: '14px', lineHeight: '20px', fontWeight: 600 }} }}, '欢迎动画配色'),
          h('div', {{ style: {{ fontSize: '12px', lineHeight: '18px', marginTop: '3px', color: 'var(--dsw-alias-label-secondary)' }} }}, '选择启动动画的深色或浅色画面，下次播放时生效。')
        ),
        h('div', {{ role: 'group', 'aria-label': '选择欢迎动画配色', style: segStyle }},
          ...choices.map(([value, label]) => {{
            const active = theme === value;
            return h('button', {{
              key: value, type: 'button', 'aria-pressed': active,
              onClick: () => setTheme(value),
              style: buttonStyle(active),
            }}, label);
          }})
        )
      );
    }}

    return {{
      inject: ['slots'],
      apply(ctx) {{
        ctx.slots.inject('shell.overlay', () => ctx.slots.register({{
          name: 'shell.overlay', id: 'welcome-antigravity', order: 5000,
        }}, WelcomeIntro));
        ctx.slots.inject('plugins.bundle.config', () => ctx.slots.register({{
          name: 'plugins.bundle.config', id: 'welcome-antigravity-settings',
          key: '@local/dsh-welcome-antigravity',
        }}, WelcomeSettings));
      }},
    }};
  }},
}});
"""
    (OUT / "client.js").write_text(client, encoding="utf-8")
    print("runtime", len(runtime), "chars", RUNTIME.stat().st_size, "bytes")
    print("client", (OUT / "client.js").stat().st_size, "bytes")
    print("plugin", OUT)


if __name__ == "__main__":
    build_plugin()
