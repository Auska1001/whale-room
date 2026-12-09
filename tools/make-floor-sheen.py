"""生成地板反光层：assets/floor-sheen.png

思路：
  1. 把底图**上下翻转**，只保留亮部（模拟倒影）；
  2. 反光**只允许落在地板上**——用三个条件把别的地方全排除：
     a. 颜色：地板是偏蓝的深色（亮度区间 + 蓝>红）；
     b. 抠掉地毯（椭圆，来自热区坐标）；
     c. 抠掉床（矩形，来自热区坐标）；
  3. 越靠近画面下方越强。

用法：python tools/make-floor-sheen.py
输出：assets/floor-sheen.png + screens/floor-sheen-check.png（蒙版体检图）
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "assets" / "sample-room.png"

# 底图 1280×853；下面这些来自 room-data.js 的热区（viewBox 1536×1024，等比缩小 5/6）
SCALE = 1280 / 1536
RUG = (604, 679, 366, 225)     # x, y, w, h —— 地毯
BED = (96, 403, 702, 409)      # 床（含床头柜那一带）


def to_img(box):
    x, y, w, h = box
    return (x * SCALE, y * SCALE, (x + w) * SCALE, (y + h) * SCALE)


def main():
    art = Image.open(SRC).convert("RGB")
    w, h = art.size
    a = np.asarray(art).astype(np.float32)
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b

    # ── a. 地板颜色：偏蓝、暗、不艳 ──
    is_floor = (lum > 42) & (lum < 118) & (b > r + 10) & (b >= g) & (b - r < 60)
    floor = is_floor.astype(np.uint8) * 255

    # ── b/c. 抠掉地毯和床 ──
    m = Image.fromarray(floor, "L")
    d = ImageDraw.Draw(m)
    d.ellipse(to_img(RUG), fill=0)
    d.rectangle(to_img(BED), fill=0)
    # 边缘收 2px，别让反光糊到家具边上
    m = m.filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(2.4))
    fa = np.asarray(m).astype(np.float32) / 255.0

    # ── 反光本体 ──
    flipped = np.flipud(lum)
    refl = np.clip((flipped - 92) / 135.0, 0, 1) ** 1.4
    yy = np.linspace(0, 1, h)[:, None]
    depth = np.clip((yy - 0.42) / 0.58, 0, 1) ** 0.8
    alpha = refl * fa * depth

    rgb = np.clip(np.flipud(a) * 1.06 + 5, 0, 255)
    out = np.dstack([rgb, (alpha * 255)]).astype(np.uint8)
    img = Image.fromarray(out, "RGBA")
    img.save(ROOT / "assets" / "floor-sheen.png")

    # ── 体检图：蒙版盖在原图上（红色 = 允许反光的地板）──
    check = art.convert("RGBA").copy()
    tint = Image.new("RGBA", (w, h), (255, 70, 70, 0))
    tint.putalpha(m.point(lambda v: int(v * 0.45)))
    check = Image.alpha_composite(check, tint)
    (ROOT / "screens").mkdir(exist_ok=True)
    check.save(ROOT / "screens" / "floor-sheen-check.png")

    print(f"反光覆盖像素: {int((alpha > 0.02).sum())} / {w * h}")
    print("->", ROOT / "assets" / "floor-sheen.png")


if __name__ == "__main__":
    main()
