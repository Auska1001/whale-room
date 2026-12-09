"""生成「阳光从窗户射进来」的半透明光斑 PNG。

为什么要烤成图片：这个环境里 SVG 渐变填充 + mix-blend-mode 的合成有坑，
同样的形状填纯色能出来、填渐变就消失。烤成位图就绕过去了，
浏览器这边只剩 opacity 和 mix-blend-mode 两个简单属性。

用法：
    python tools/make-beam.py                # 输出 assets/beam.png
    python tools/make-beam.py --strength 0.8 # 调最亮处的不透明度

坐标沿用底图的像素坐标（1280×853），和 sample-room.png 一一对应，
所以在页面里直接铺满即可，不用再算位置。

换了自己的窗户，改 QUAD 四个点：
  上边 = 窗玻璃下沿（光从这儿进来），下边 = 光斑在屋里的远端。
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent

# 窗台（上边）两个点 → 屋里（下边）两个点，底图像素坐标
QUAD = [(733, 233), (1083, 379), (958, 571), (608, 425)]
SIZE = (1280, 853)          # 与底图一致
COLOR = (255, 238, 212)     # 暖白（偏白，靠透明度出光感）


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "assets" / "beam.png"))
    ap.add_argument("--art", default=str(ROOT / "assets" / "sample-room.png"))
    ap.add_argument("--strength", type=float, default=0.95, help="最亮处 alpha")
    ap.add_argument("--feather", type=float, default=26, help="边缘羽化半径(px)")
    args = ap.parse_args()

    w, h = SIZE

    # ① 四边形遮罩，羽化出软边
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon(QUAD, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(args.feather))
    m = np.asarray(mask).astype(np.float32) / 255.0

    # ② 沿线方向的衰减：越往屋里越淡
    a, b, c, d = QUAD
    m1 = np.array([(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], dtype=np.float32)   # 窗台中点
    m2 = np.array([(d[0] + c[0]) / 2, (d[1] + c[1]) / 2], dtype=np.float32)   # 远端中点
    v = m2 - m1
    vv = float(v @ v)

    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    t = ((xs - m1[0]) * v[0] + (ys - m1[1]) * v[1]) / vv     # 0=窗台, 1=远端
    ramp = np.clip(1.0 - 0.55 * t, 0, 1) ** 1.0

    # ③ 靠窗那一侧再亮一点（光刚进来的地方最刺眼）
    glow = np.exp(-(((xs - m1[0]) ** 2 + (ys - m1[1]) ** 2) / (2 * 260.0 ** 2)))
    light = np.clip(ramp * 0.9 + glow * 0.5, 0, 1)

    alpha = np.clip(m * light * args.strength, 0, 1)

    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[:, :, 0], rgba[:, :, 1], rgba[:, :, 2] = COLOR
    rgba[:, :, 3] = (alpha * 255).astype(np.uint8)
    out = Image.fromarray(rgba, "RGBA")
    out.save(args.out)
    print(f"写出 {args.out}  ({Path(args.out).stat().st_size / 1024:.0f} KB)")

    # 预览：把光斑按 screen 叠到底图上，看效果
    art = Image.open(args.art).convert("RGBA")
    base = np.asarray(art).astype(np.float32) / 255.0
    lay = rgba.astype(np.float32) / 255.0
    al = lay[:, :, 3:4]
    screen = 1 - (1 - base[:, :, :3]) * (1 - lay[:, :, :3])
    comp = base[:, :, :3] * (1 - al) + screen * al
    preview = ROOT / "screens" / "beam-preview.png"
    Image.fromarray((np.clip(comp, 0, 1) * 255).astype(np.uint8)).save(preview)
    print(f"预览 {preview}")


if __name__ == "__main__":
    main()
