#!/usr/bin/env python3
"""紙の黄ばみを測る。明るい画素（L>200, OpenCVのLabスケール）の b* 中央値を出す。
使い方: python3 yellow.py 画像パス [画像パス ...]
出力: ファイル名  b*中央値  yellow=0/1（6以上で1）
"""
import sys

import numpy as np
from PIL import Image


def yellow_b(path):
    im = Image.open(path).convert("RGB")
    im.thumbnail((800, 800))
    lab = np.asarray(im.convert("LAB"))  # PILのLab: Lは0-255、a,bは符号付き8bit
    L = lab[..., 0].astype(float) * 100 / 255
    b = lab[..., 2].view(np.int8).astype(float)
    m = L > 78  # OpenCVのL>200に相当
    if m.mean() < 0.02:
        return 0.0
    return float(np.median(b[m]))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    for p in sys.argv[1:]:
        v = yellow_b(p)
        print(f"{p}\t{v:.1f}\tyellow={int(v >= 6)}")
