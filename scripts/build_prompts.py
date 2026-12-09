"""Embed the editable teacher prompts in the two offline workshop pages."""
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HEADINGS = ("老師原本嘅諗法", "❌ 無效講法", "✅ 有效講法", "🔁 第二輪回饋示範", "💡 課堂用法")


def read_prompt(path):
    parts = re.split(r"^## (.+?)\s*\n", path.read_text(), flags=re.M)
    if len(parts) != 11 or not all(title.startswith(expected) for title, expected in zip(parts[1::2], HEADINGS)):
        raise ValueError(f"{path.name}: expected the five workshop sections")
    idea, bad, good, fix, use = (part.strip() for part in parts[2::2])
    match = re.fullmatch(r"```[^\n]*\n(.*?)\n```", good, re.S)
    if not match:
        raise ValueError(f"{path.name}: wrap the effective prompt in one code block")
    return dict(idea=idea, bad=bad, good=match[1].strip(), fix=fix, use=use)


def preview(slug):
    """Render one still frame of the editable classroom drawing for the catalogue."""
    lesson = (ROOT / f"{slug}.html").read_text()
    match = re.search(r'<svg\b[^>]*\bdata-observe-svg=[^>]*>.*?</svg>', lesson, re.S)
    if not match:
        raise ValueError(f"{slug}: missing classroom observation SVG")
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    svg = ET.fromstring(match.group())
    for parent in svg.iter():
        for child in list(parent):
            frames = child.attrib.get("data-frame", "").split()
            if child.tag.endswith("}style") or (frames and "1" not in frames):
                parent.remove(child)
                continue
            child.attrib.pop("hidden", None)
            child.attrib.pop("tabindex", None)
    svg.set("font-family", "PingFang TC, Microsoft JhengHei, sans-serif")
    return ET.tostring(svg, encoding="unicode")


def embed(path, data, element="promptLibrary"):
    html = path.read_text()
    encoded = json.dumps(data, ensure_ascii=False, indent=2).replace("<", "\\u003c")
    opening = f'<script type="application/json" id="{element}">'
    content = f"{opening}\n{encoded}\n</script>"
    new, count = re.subn(re.escape(opening) + r".*?</script>", lambda _: content, html, flags=re.S)
    if count != 1:
        raise ValueError(f"{path.name}: expected one promptLibrary")
    if new != html:
        path.write_text(new)


def main():
    home = ROOT / "index.html"
    deck = ROOT / "簡報-同AI好好溝通-中學版.html"
    paths = sorted((ROOT / "prompts").glob("*.md"))
    library = {path.stem: read_prompt(path) for path in paths}
    slugs = re.findall(r"\bslug:\s*'([^']+)'", home.read_text())
    if len(slugs) != len(set(slugs)) or set(slugs) != set(library):
        raise ValueError("Expected one Markdown file per homepage lesson")
    selected = re.findall(r"\bslug:\s*'([^']+)'", deck.read_text())
    if not selected or len(selected) != len(set(selected)) or not set(selected) <= set(slugs):
        raise ValueError("Expected unique workshop examples from the catalogue in the deck")
    embed(home, {slug: library[slug] for slug in slugs})
    embed(home, {slug.split("-", 1)[0]: preview(slug) for slug in slugs}, "previewLibrary")
    embed(deck, {slug: library[slug]["good"] for slug in selected})


if __name__ == "__main__":
    main()
