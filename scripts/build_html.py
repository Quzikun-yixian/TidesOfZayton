#!/usr/bin/env python3
"""Assemble the single-file immersive HTML (or a dev variant with external assets)."""
from __future__ import annotations

import argparse
import base64
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web_src"

IMAGE_KEYS = ["hero", "office", "quay", "ship", "aerial", "sunset"]
STAT_OBJS = "18,930"
STAT_TRIS = "18,930 对象"


def data_uri(path: Path, mime: str) -> str:
    b = path.read_bytes()
    return f"data:{mime};base64," + base64.b64encode(b).decode("ascii")


def read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def build(dev: bool, outfile: Path):
    tpl = read(WEB / "template.html")
    css = read(WEB / "style.css")
    js = read(WEB / "app.bundle.js")
    # protect inline script terminators
    js = js.replace("</script", "<\\/script")

    # css is inlined in both modes so that the final single file has no external CSS
    html = tpl.replace("/*__CSS__*/", css)
    html = html.replace("{{STAT_TRIS}}", STAT_TRIS).replace("{{STAT_OBJS}}", STAT_OBJS)

    for key in IMAGE_KEYS:
        p = WEB / "renders" / f"{key}.jpg"
        if not p.exists():
            # graceful dev placeholder: a tiny dark SVG instead of a broken image
            uri = "data:image/svg+xml;charset=utf-8," + (
                "%3Csvg xmlns='http://www.w3.org/2000/svg' width='1600' height='900'%3E"
                "%3Crect width='1600' height='900' fill='%230c1315'/%3E"
                "%3Ctext x='800' y='460' fill='%23a48b67' font-size='44' text-anchor='middle' "
                "font-family='serif'%3E刺桐潮生 · " + key + "%3C/text%3E%3C/svg%3E"
            )
            if not dev:
                print(f"[warn] missing render {p}; using placeholder")
        else:
            uri = f"renders/{key}.jpg" if dev else data_uri(p, "image/jpeg")
        html = html.replace("{{ASSET:" + key + "}}", uri)

    assets = {
        "sky": "assets/sky.jpg" if dev else data_uri(WEB / "assets" / "sky.jpg", "image/jpeg"),
        "water": "assets/water_normal.jpg" if dev else data_uri(WEB / "assets" / "water_normal.jpg", "image/jpeg"),
    }
    assets_js = "window.__ZAYTON_ASSETS__ = " + json.dumps(assets, ensure_ascii=False) + ";"
    if dev:
        glb_js = "/* dev: GLB loaded from zayton_harbor_opt.glb */"
        app_tag = '<script src="app.bundle.js" defer></script>'
    else:
        glb_path = WEB / "zayton_harbor_opt.glb"
        if not glb_path.exists():
            raise SystemExit(f"missing GLB: {glb_path}")
        b64 = base64.b64encode(glb_path.read_bytes()).decode("ascii")
        glb_js = 'window.__ZAYTON_GLB_B64__="' + b64 + '";'
        app_tag = "<script>" + js + "</script>"
    html = html.replace("/*__ASSETS__*/", assets_js)
    html = html.replace("/*__GLB__*/", glb_js)
    html = html.replace("<script>/*__APP__*/</script>", app_tag)
    outfile.parent.mkdir(parents=True, exist_ok=True)
    outfile.write_text(html, encoding="utf-8")
    print(f"[html] {outfile} ({outfile.stat().st_size/1024/1024:.2f} MB) dev={dev}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev", action="store_true")
    ap.add_argument("--out", default=str(WEB / "dev.html"))
    args = ap.parse_args()
    build(args.dev, Path(args.out))


if __name__ == "__main__":
    main()
