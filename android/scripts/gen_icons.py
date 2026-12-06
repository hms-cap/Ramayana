#!/usr/bin/env python3
"""Generate Android launcher icons, adaptive foregrounds, and TWA splash drawables
from site/static/icons/icon-512.png."""
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "site" / "static" / "icons" / "icon-512.png"
RES = ROOT / "android" / "app" / "src" / "main" / "res"

LEGACY_SIZES = {
    "mdpi": 48,
    "hdpi": 72,
    "xhdpi": 96,
    "xxhdpi": 144,
    "xxxhdpi": 192,
}

ADAPTIVE_FG_SIZES = {
    "mdpi": 108,
    "hdpi": 162,
    "xhdpi": 216,
    "xxhdpi": 324,
    "xxxhdpi": 432,
}

SPLASH_SIZES = {
    "mdpi": 128,
    "hdpi": 192,
    "xhdpi": 256,
    "xxhdpi": 384,
    "xxxhdpi": 512,
}


def rounded_mask(size: int, radius: int) -> Image.Image:
    m = Image.new("L", (size, size), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, size - 1, size - 1], radius=radius, fill=255)
    return m


def circle_mask(size: int) -> Image.Image:
    m = Image.new("L", (size, size), 0)
    ImageDraw.Draw(m).ellipse([0, 0, size - 1, size - 1], fill=255)
    return m


def main() -> None:
    src = Image.open(SRC).convert("RGBA")

    # 1. Legacy launcher icons (rounded square + round)
    for dpi, sz in LEGACY_SIZES.items():
        d = RES / f"mipmap-{dpi}"
        d.mkdir(parents=True, exist_ok=True)
        resized = src.resize((sz, sz), Image.Resampling.LANCZOS)

        sq = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
        sq.paste(resized, (0, 0), rounded_mask(sz, max(4, int(sz * 0.18))))
        sq.save(d / "ic_launcher.png", optimize=True)

        rd = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
        rd.paste(resized, (0, 0), circle_mask(sz))
        rd.save(d / "ic_launcher_round.png", optimize=True)

    # 2. Adaptive icon foreground (72% scale centered inside 108dp canvas so arch/lotus stay inside safe zone)
    for dpi, sz in ADAPTIVE_FG_SIZES.items():
        d = RES / f"mipmap-{dpi}"
        d.mkdir(parents=True, exist_ok=True)
        inner = int(round(sz * 0.72))
        resized = src.resize((inner, inner), Image.Resampling.LANCZOS)
        canvas = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
        off = (sz - inner) // 2
        canvas.paste(resized, (off, off), rounded_mask(inner, max(4, int(inner * 0.14))))
        canvas.save(d / "ic_launcher_foreground.png", optimize=True)

    # 3. TWA splash screen icon (rounded square on transparent canvas; backgroundColor fills the screen)
    for dpi, sz in SPLASH_SIZES.items():
        d = RES / f"drawable-{dpi}"
        d.mkdir(parents=True, exist_ok=True)
        resized = src.resize((sz, sz), Image.Resampling.LANCZOS)
        splash = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
        splash.paste(resized, (0, 0), rounded_mask(sz, max(8, int(sz * 0.20))))
        splash.save(d / "splash.png", optimize=True)

    print(f"Generated Android mipmap & splash assets from {SRC.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
