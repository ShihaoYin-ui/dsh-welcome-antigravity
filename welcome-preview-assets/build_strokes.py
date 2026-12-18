from pathlib import Path


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def data_uri(path: Path, mime: str) -> str:
    import base64

    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


def main():
    template = (HERE / "template-strokes.html").read_text(encoding="utf-8")
    html = template.replace("__TITLE_FONT__", data_uri(HERE / "alexbrush.woff2", "font/woff2"))
    html = html.replace("__WHALE_SRC__", data_uri(HERE / "whale-mask.png", "image/png"))
    stroke_data = (HERE / "stroke-data.json").read_text(encoding="utf-8")
    html = html.replace("__STROKE_DATA__", stroke_data)

    if "__TITLE_FONT__" in html or "__WHALE_SRC__" in html or "__STROKE_DATA__" in html:
        raise SystemExit("A template placeholder was left unresolved.")

    target = ROOT / "dsh-welcome-antigravity-strokes.html"
    target.write_text(html, encoding="utf-8", newline="\n")
    print(f"Built {target.name}: {target.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
