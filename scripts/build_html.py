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


def build(dev: bool, outfile: Path, online: bool = False,
          asset_prefix: str = "web_src/", glb_url: str = "model/zayton_harbor.glb",
          glb_cdn: str = "", glb_raw: str = "", offline_url: str = "offline.html",
          glb_size: int = 0):
    tpl = read(WEB / "template.html")
    css = read(WEB / "style.css")
    js = read(WEB / "app.bundle.js")
    # protect inline script terminators
    js = js.replace("</script", "<\\/script")

    # css is always inlined so the page needs no external stylesheet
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
            if not (dev or online):
                print(f"[warn] missing render {p}; using placeholder")
        else:
            if dev:
                uri = f"renders/{key}.jpg"
            elif online:
                uri = f"{asset_prefix}renders/{key}.jpg"
            else:
                uri = data_uri(p, "image/jpeg")
        html = html.replace("{{ASSET:" + key + "}}", uri)

    assets = {
        "sky": ("assets/sky.jpg" if dev else
                f"{asset_prefix}assets/sky.jpg" if online else
                data_uri(WEB / "assets" / "sky.jpg", "image/jpeg")),
        "water": ("assets/water_normal.jpg" if dev else
                  f"{asset_prefix}assets/water_normal.jpg" if online else
                  data_uri(WEB / "assets" / "water_normal.jpg", "image/jpeg")),
    }
    assets_js = "window.__ZAYTON_ASSETS__ = " + json.dumps(assets, ensure_ascii=False) + ";"
    if dev:
        glb_js = "/* dev: GLB loaded from zayton_harbor_opt.glb */"
        app_tag = '<script src="app.bundle.js" defer></script>'
    elif online:
        rel = glb_url.lstrip("/")
        cdn = glb_cdn or f"https://cdn.jsdelivr.net/gh/Quzikun-yixian/TidesOfZayton@main/{rel}"
        raw = glb_raw or f"https://raw.githubusercontent.com/Quzikun-yixian/TidesOfZayton/main/{rel}"
        size = glb_size
        if not size:
            for candidate in (ROOT / glb_url, WEB / Path(glb_url).name, WEB / "zayton_harbor_opt.glb"):
                if candidate.exists():
                    size = candidate.stat().st_size
                    break
        sources = [
            {"url": cdn, "label": "CDN 加速", "size": size},
            {"url": glb_url, "label": "GitHub Pages", "size": size},
            {"url": raw, "label": "GitHub Raw", "size": size},
        ]
        glb_js = "window.__ZAYTON_GLB_SOURCES__ = " + json.dumps(sources, ensure_ascii=False) + ";"
        if offline_url:
            glb_js += "\nwindow.__ZAYTON_OFFLINE_URL__ = " + json.dumps(offline_url, ensure_ascii=False) + ";"
        app_tag = "<script>" + js + "</script>"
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
    print(f"[html] {outfile} ({outfile.stat().st_size/1024/1024:.2f} MB) dev={dev} online={online}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dev", action="store_true")
    ap.add_argument("--online", action="store_true", help="external relative assets + fetchable GLB")
    ap.add_argument("--asset-prefix", default="web_src/")
    ap.add_argument("--glb-url", default="model/zayton_harbor.glb")
    ap.add_argument("--glb-cdn", default="")
    ap.add_argument("--glb-raw", default="")
    ap.add_argument("--offline-url", default="offline.html")
    ap.add_argument("--glb-size", type=int, default=0)
    ap.add_argument("--out", default=str(WEB / "dev.html"))
    args = ap.parse_args()
    build(args.dev, Path(args.out), online=args.online,
          asset_prefix=args.asset_prefix, glb_url=args.glb_url,
          glb_cdn=args.glb_cdn, glb_raw=args.glb_raw, offline_url=args.offline_url,
          glb_size=args.glb_size)


if __name__ == "__main__":
    main()
