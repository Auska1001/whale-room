"""生成「轻微摆动」用的两张蒙版：窗帘、绿植。

原理：把底图再叠一层「同样的图 + 蒙版」，让这一层做极小幅度的位移/旋转，
就只会看到被蒙住的部分在动 —— 不用重画，也不影响原来的点击热区。

用法：
    python tools/make-sway-masks.py

输出：
    assets/sway-curtain.png   窗帘区域（手工框定）
    assets/sway-plants.png    绿植区域（按颜色识别）
    screens/sway-masks.png    体检图（红=窗帘，绿=植物）
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "assets" / "sample-room.png"

# 窗帘：左右两块（底图像素坐标 x0, y0, x1, y1）
CURTAINS = [
    (668, 55, 736, 432),      # 左窗帘
    (1092, 150, 1146, 432),   # 右窗帘
]


def main():
    art = Image.open(SRC).convert("RGB")
    w, h = art.size

    # ── 窗帘：两个矩形 + 羽化 ──
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    for box in CURTAINS:
        d.rectangle(box, fill=255)
    m = m.filter(ImageFilter.GaussianBlur(6))
    curtain = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    curtain.putalpha(m)
    curtain.save(ROOT / "assets" / "sway-curtain.png")

    # ── 绿植：偏绿的像素 ──
    a = np.asarray(art).astype(np.int16)
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    green = (g > 55) & (g > r * 1.12) & (g > b * 1.05) & (g - r > 8)
    pm = Image.fromarray((green * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(2.5))
    plants = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    plants.putalpha(pm)
    plants.save(ROOT / "assets" / "sway-plants.png")

    # ── 体检图 ──
    prev = art.convert("RGBA")
    tint = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    td = ImageDraw.Draw(tint)
    for box in CURTAINS:
        td.rectangle(box, fill=(255, 60, 60, 90))
    green_layer = Image.new("RGBA", (w, h), (0, 220, 120, 0))
    green_layer.putalpha(pm.point(lambda v: int(v * 0.55)))
    prev = Image.alpha_composite(prev, tint)
    prev = Image.alpha_composite(prev, green_layer)
    (ROOT / "screens").mkdir(exist_ok=True)
    prev.save(ROOT / "screens" / "sway-masks.png")

    print("窗帘像素:", int(np.asarray(m).sum() // 255))
    print("绿植像素:", int(green.sum()))
    print("->", ROOT / "assets" / "sway-curtain.png", (ROOT / "assets" / "sway-plants.png"))


if __name__ == "__main__":
    main()
