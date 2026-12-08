#!/usr/bin/env python3
"""Render diagrams to PNG for slides, with the framing the talks use.

Each entry crops the diagram to a box in its SVG user units (x, y, width,
height), so a re-render after a diagram change fits the image box a deck
already holds. Output goes to renders/<name>.png at 2400 px wide.

Rendering uses headless Chromium through Playwright, which draws the
embedded raster images some diagrams carry. Run with a Python that has
Playwright and its browsers installed:

    <python-with-playwright> scripts/render_slide_pngs.py [name ...]
"""
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DIAGRAMS = ROOT / "docs" / "diagrams"
OUT = ROOT / "renders"
WIDTH_PX = 2400

# name: crop box in SVG user units (x, y, width, height)
CROPS = {
    "panda_system_epic": (112, 66, 1378, 849.1),
    "epic_ai_stack": (30, 24, 1140, 689.7),
    "epicprod_task_catalog": (32, 14, 1142, 818.6),
    "pcs_system": (37, 11, 1165, 853),
    "epicprod_dataflow": (27, 5, 1245, 622),
}


def framed_svg(path, box):
    x, y, w, h = box
    txt = path.read_text()
    txt = re.sub(r'viewBox="[^"]*"', f'viewBox="{x} {y} {w} {h}"', txt, count=1)
    head, rest = txt.split(">", 1)
    head = re.sub(r'\s(?:width|height)="[^"]*"', "", head)
    head = head.replace("<svg", f'<svg width="{w}" height="{h}"', 1)
    return head + ">" + rest


def main(names):
    OUT.mkdir(exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for name in names:
            box = CROPS[name]
            svg = framed_svg(DIAGRAMS / f"{name}.svg", box)
            page = browser.new_page(
                viewport={"width": int(round(box[2])), "height": int(round(box[3]))},
                device_scale_factor=WIDTH_PX / box[2],
            )
            page.set_content(f'<!doctype html><body style="margin:0;background:white">{svg}</body>')
            out = OUT / f"{name}.png"
            page.locator("svg").first.screenshot(path=str(out))
            page.close()
            print(out.relative_to(ROOT))
        browser.close()


if __name__ == "__main__":
    unknown = [n for n in sys.argv[1:] if n not in CROPS]
    if unknown:
        sys.exit(f"unknown diagram(s): {', '.join(unknown)}; known: {', '.join(CROPS)}")
    main(sys.argv[1:] or list(CROPS))
