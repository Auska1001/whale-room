"""从等距底图里抠出「窗玻璃」的蒙版，给窗外天空层用。

用法：
    python tools/make-glass-mask.py                  # 用下面的默认参数
    python tools/make-glass-mask.py --seed 900 200   # 改种子点（必须落在玻璃上）

输出：assets/glass-mask.png（1280×853，玻璃处白色不透明，其余透明）

换了自己的房间图，要改三个东西：
  1. --seed        种子点，取窗户玻璃正中间的一个像素（底图像素坐标）
  2. --region      搜索范围 x0 y0 x1 y1，框住窗户，避免选中房间里别的浅蓝色东西
  3. --color       玻璃的颜色判据

判据默认是这张图测出来的：玻璃 ≈ RGB(188,215,253)，所以
    b > 235 且 b-r > 45 且 g > 195
你的图光线不同，先取几个玻璃上的像素看看，再调这三个阈值。
"""
import argparse
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=str(ROOT / "assets" / "sample-room.png"))
    ap.add_argument("--out", default=str(ROOT / "assets" / "glass-mask.png"))
    ap.add_argument("--seed", nargs=2, type=int, default=[900, 200], metavar=("X", "Y"),
                    help="玻璃上的一个像素（底图坐标，不是 viewBox）")
    ap.add_argument("--region", nargs=4, type=int, default=[720, 60, 1090, 520],
                    metavar=("X0", "Y0", "X1", "Y1"), help="窗户的搜索框")
    ap.add_argument("--b-min", type=int, default=235)
    ap.add_argument("--b-r-min", type=int, default=45)
    ap.add_argument("--g-min", type=int, default=195)
    ap.add_argument("--blur", type=float, default=1.6, help="边缘羽化半径")
    args = ap.parse_args()

    im = Image.open(args.src).convert("RGB")
    a = np.asarray(im).astype(np.int16)
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]

    mask = (b > args.b_min) & ((b - r) > args.b_r_min) & (g > args.g_min)
    x0, y0, x1, y1 = args.region
    region = np.zeros_like(mask)
    region[max(0, y0):y1, max(0, x0):x1] = True
    mask &= region

    sx, sy = args.seed
    if not mask[sy, sx]:
        raise SystemExit(f"种子点 ({sx},{sy}) 不是玻璃色，先换个点或调阈值")

    # 只保留种子点所在的那一块，房间里的浅蓝物体（屏幕、椅垫）会被排除
    H, W = mask.shape
    seen = np.zeros_like(mask)
    q = deque([(sy, sx)])
    seen[sy, sx] = True
    n = 0
    while q:
        y, x = q.popleft()
        n += 1
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < H and 0 <= nx < W and mask[ny, nx] and not seen[ny, nx]:
                seen[ny, nx] = True
                q.append((ny, nx))

    alpha = Image.fromarray((seen * 255).astype(np.uint8), "L")
    alpha = alpha.filter(ImageFilter.GaussianBlur(args.blur))

    out = Image.new("RGBA", im.size, (255, 255, 255, 0))
    out.putalpha(alpha)
    out.save(args.out)

    # 体检图：命中的地方涂红，方便肉眼确认没多也没少
    prev = im.convert("RGBA")
    red = Image.new("RGBA", im.size, (255, 0, 0, 0))
    red.putalpha(alpha.point(lambda v: int(v * 0.45)))
    check = ROOT / "screens" / "mask-preview.png"
    check.parent.mkdir(exist_ok=True)
    Image.alpha_composite(prev, red).save(check)

    print(f"玻璃像素 {n} 个 -> {args.out}")
    print(f"体检图 -> {check}")


if __name__ == "__main__":
    main()
