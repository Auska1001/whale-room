"""生成两盏台灯的暖黄光晕（一张半透明 PNG，两张灯一起）。

为什么用 PNG + 高斯：
  - 高斯衰减没有半径边界，不会出现「一个球」的硬边；
  - 位图 + opacity 在这个环境里最稳（SVG 渐变 + 混合模式踩过坑）。

用法：
    python tools/make-lamps.py                 # 输出 assets/lamps.png
    python tools/make-lamps.py --sigma 120     # 光晕更大
    python tools/make-lamps.py --strength 0.7  # 更亮

坐标是底图像素（1280×853）。换了自己的图，改 LAMPS 里的中心点：
  床头灯 ≈ 灯罩中心，桌上灯同理。
图片按半分辨率生成（640×427），CSS 拉伸到画布，渐变放大看不出差别，体积小 4 倍。
"""
import argparse
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ART_W, ART_H = 1280, 853
OUT_W, OUT_H = 640, 427          # 半分辨率

# (x, y, sigma, 强度) —— 底图像素坐标
LAMPS = [
    (408, 236, 95, 0.55),        # 床头柜上的灯
    (837, 300, 100, 0.52),       # 桌面上的台灯
]
CORE_SIGMA = 38                  # 灯罩里那点亮心
CORE_MIX = 0.55                  # 亮心偏白的程度
BODY = np.array([255, 202, 132], dtype=np.float32)    # 暖黄
CORE = np.array([255, 238, 208], dtype=np.float32)    # 亮心偏白


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "assets" / "lamps.png"))
    ap.add_argument("--art", default=str(ROOT / "assets" / "sample-room.png"))
    ap.add_argument("--sigma", type=float, default=1.0, help="整体放大/缩小光晕")
    ap.add_argument("--strength", type=float, default=1.0, help="整体亮度倍数")
    args = ap.parse_args()

    k = OUT_W / ART_W
    ys, xs = np.mgrid[0:OUT_H, 0:OUT_W].astype(np.float32)
    # 换算回底图坐标，方便按底图读数
    X = xs / k
    Y = ys / k

    alpha = np.zeros((OUT_H, OUT_W), dtype=np.float32)
    core = np.zeros((OUT_H, OUT_W), dtype=np.float32)
    for (cx, cy, sigma, strength) in LAMPS:
        d2 = (X - cx) ** 2 + (Y - cy) ** 2
        s = sigma * args.sigma
        alpha += strength * np.exp(-d2 / (2 * s * s))
        core += np.exp(-d2 / (2 * CORE_SIGMA * CORE_SIGMA))

    alpha = np.clip(alpha * args.strength, 0, 1)
    core = np.clip(core, 0, 1)[..., None]

    rgb = BODY[None, None, :] * (1 - core * CORE_MIX) + CORE[None, None, :] * (core * CORE_MIX)

    rgba = np.zeros((OUT_H, OUT_W, 4), dtype=np.uint8)
    rgba[:, :, :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = (alpha * 255).astype(np.uint8)
    Image.fromarray(rgba, "RGBA").save(args.out)
    print(f"写出 {args.out}  ({Path(args.out).stat().st_size / 1024:.0f} KB)")

    # 预览：按普通混合叠到底图上（和页面里的合成方式一致）
    art = Image.open(args.art).convert("RGBA")
    base = np.asarray(art).astype(np.float32) / 255.0
    lay = np.asarray(Image.fromarray(rgba, "RGBA").resize(art.size, Image.LANCZOS)).astype(np.float32) / 255.0
    al = lay[:, :, 3:4]
    comp = base[:, :, :3] * (1 - al) + lay[:, :, :3] * al
    pre = ROOT / "screens" / "lamps-preview.png"
    Image.fromarray((np.clip(comp, 0, 1) * 255).astype(np.uint8)).save(pre)
    print(f"预览 {pre}")


if __name__ == "__main__":
    main()
