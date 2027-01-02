#!/usr/bin/env python3
"""「ホイヘンス」の自作3Dモデルを作る（降下モジュール。パラシュートで降りているときの姿）。

使い方: python3 scripts/model_huygens.py <出力.glb>

形は、公開されている想像図（ESA・NASA）と実物大模型の写真を見比べて、部品を組み立てたもの。画像は貼っていない。
資料の一覧は docs/sources.md。箱や筒などの部品を作る関数は model_hayabusa.py のものを使う。
座標（m）：z が上（パラシュートの側）。

公式の値：耐熱シールドを付けた全体のさしわたし 2.7 m（ESA）。
推定：降下モジュールの直径（1.3 m とした）と高さ、各部品の位置・大きさ・数、色。
"""
import math
import sys

import numpy as np

import model_hayabusa as m

m.COLORS.clear()
m.COLORS.update({  # 色, 金属っぽさ, ざらつき
    'skin': ((0.58, 0.46, 0.22), 0.30, 0.50),
    'skin_dark': ((0.30, 0.23, 0.10), 0.30, 0.55),
    'deck': ((0.64, 0.52, 0.27), 0.25, 0.55),
    'silver': ((0.66, 0.67, 0.68), 0.45, 0.40),
    'cloth': ((0.82, 0.76, 0.62), 0.0, 0.9),
    'black': ((0.03, 0.03, 0.035), 0.0, 0.8),
    'glass': ((0.05, 0.07, 0.12), 0.2, 0.3),
    'line': ((0.85, 0.83, 0.76), 0.0, 0.8),
})
m.TRIANGLES.clear()
m.TRIANGLES.update({name: [] for name in m.COLORS})

R = 0.65           # 降下モジュールの半径
Z_BAND = 0.10      # 下の帯の上端（つばの高さ）
Z_DECK = 0.42      # 上の台の高さ
R_DECK = 0.53      # 上の台の半径
NOSE = 1.25        # 底の丸みの半径


def polar(r, deg, z):
    t = math.radians(deg)
    return np.array((r * math.cos(t), r * math.sin(t), z))


def lathe(color, profile, sides=72):
    """(半径, 高さ) の折れ線を z 軸のまわりに回した面。"""
    for (r0, z0), (r1, z1) in zip(profile, profile[1:]):
        for i in range(sides):
            a, b = 360 * i / sides, 360 * (i + 1) / sides
            m.quad(color, polar(r0, a, z0), polar(r0, b, z0), polar(r1, b, z1), polar(r1, a, z1))


def obox(color, center, size, deg):
    """z 軸のまわりに deg 回した箱。size は（外向き, 横, 高さ）。"""
    t = math.radians(deg)
    out, side, up = np.array((math.cos(t), math.sin(t), 0)), np.array((-math.sin(t), math.cos(t), 0)), np.array((0, 0, 1))
    c, h = np.array(center, float), np.array(size, float) / 2
    p = [c + sx * h[0] * out + sy * h[1] * side + sz * h[2] * up for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    for i, j, k, l in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        m.quad(color, p[i], p[j], p[k], p[l])


def ring(color, center, radius, normal, thick=0.006, sides=24):
    n = np.array(normal, float) / np.linalg.norm(normal)
    u = np.cross(n, (0, 0, 1) if abs(n[2]) < 0.9 else (1, 0, 0))
    u /= np.linalg.norm(u)
    v = np.cross(n, u)
    pts = [np.array(center) + radius * (math.cos(t) * u + math.sin(t) * v) for t in np.linspace(0, 2 * math.pi, sides + 1)]
    for a, b in zip(pts, pts[1:]):
        m.cylinder(color, a, b, thick, sides=6, cap=False)


def body():
    # 底の丸い面（球の一部）
    dome = []
    for i in range(13):
        r = R * i / 12
        dome.append((r, -(NOSE - math.sqrt(NOSE ** 2 - r ** 2))))
    depth = dome[-1][1]
    dome = [(r, z - depth) for r, z in dome]  # ふちが z = 0
    lathe('skin', dome)
    # 下の帯 → つば → ななめの壁 → 上の台
    lathe('skin', [(R, 0), (R, Z_BAND)])
    lathe('silver', [(R, Z_BAND), (R + 0.03, Z_BAND), (R + 0.03, Z_BAND + 0.02), (R - 0.005, Z_BAND + 0.02)])
    lathe('skin', [(R - 0.005, Z_BAND + 0.02), (R_DECK + 0.01, Z_DECK - 0.02), (R_DECK, Z_DECK)])
    lathe('deck', [(R_DECK, Z_DECK), (0, Z_DECK)])
    lathe('silver', [(R + 0.004, 0.0), (R + 0.012, 0.005), (R + 0.004, 0.012)])
    # ななめの壁のたての継ぎ目（36本）
    for i in range(36):
        a = 10 * i
        m.cylinder('skin_dark', polar(R + 0.001, a, Z_BAND + 0.025), polar(R_DECK + 0.012, a, Z_DECK - 0.02), 0.007, sides=6, cap=False)
    # 底の小さな羽根（降下中に機体をゆっくり回す。36枚）
    for i in range(36):
        a = 10 * i + 5
        r = 0.56
        z = -(NOSE - math.sqrt(NOSE ** 2 - r ** 2)) - depth - 0.02
        obox('skin_dark', polar(r, a, z), (0.07, 0.008, 0.05), a + 25)


def side_parts():
    # 電波高度計のアンテナ（ひしゃく形の箱。4つ）
    for a in (40, 130, 220, 310):
        obox('silver', polar(R + 0.07, a, 0.055), (0.15, 0.13, 0.035), a)
        obox('skin_dark', polar(R + 0.075, a, 0.076), (0.12, 0.10, 0.008), a)
    # 大気を調べる装置の腕（2本。向かい合わせ）
    for a in (85, 265):
        tip = polar(R + 0.40, a, 0.075)
        m.cylinder('silver', polar(R - 0.01, a, 0.06), tip, 0.012, sides=8)
        ring('silver', polar(R + 0.42, a, 0.075), 0.045, polar(1, a + 90, 0))
        m.cylinder('silver', polar(R + 0.22, a, 0.03), polar(R + 0.22, a, 0.11), 0.008, sides=6)
        ring('silver', polar(R + 0.22, a, 0.125), 0.03, polar(1, a, 0))
    # カメラと分光計の窓（壁から出た箱）
    a = 0
    obox('silver', polar(0.615, a, 0.27), (0.12, 0.16, 0.17), a)
    m.cylinder('glass', polar(0.676, a, 0.29), polar(0.680, a, 0.29), 0.045)
    m.cylinder('glass', polar(0.676, a, 0.215) + np.array((0, 0.04, 0)), polar(0.680, a, 0.215) + np.array((0, 0.04, 0)), 0.018)
    # 小さな吸い込み口や突起
    for a, z in ((170, 0.05), (200, 0.05), (330, 0.06)):
        m.cylinder('silver', polar(R - 0.01, a, z), polar(R + 0.09, a, z), 0.014, sides=8)
        m.cylinder('silver', polar(R + 0.09, a, z - 0.03), polar(R + 0.09, a, z + 0.03), 0.012, sides=8)


def top_parts():
    z = Z_DECK
    # パラシュートの入れ物（上が開いた箱。中に布）
    cx, cy, w, d, h, t = 0.05, 0.12, 0.44, 0.24, 0.15, 0.012
    for dx, dy, sx, sy in ((0, d / 2, w, t), (0, -d / 2, w, t), (w / 2, 0, t, d), (-w / 2, 0, t, d)):
        m.box('silver', (cx + dx, cy + dy, z + h / 2), (sx, sy, h))
    m.box('cloth', (cx, cy, z + h * 0.45), (w - t, d - t, h * 0.7))
    # 筒（パラシュートを打ち出す筒）
    m.cylinder('silver', (-0.25, 0.14, z), (-0.25, 0.14, z + 0.13), 0.065)
    m.cylinder('black', (-0.25, 0.14, z + 0.13), (-0.25, 0.14, z + 0.132), 0.052)
    # 黒い円すい形のアンテナ（2本）
    for x, y in ((-0.26, -0.20), (0.30, -0.16)):
        m.box('silver', (x, y, z + 0.008), (0.11, 0.11, 0.016))
        m.cylinder('black', (x, y, z + 0.016), (x, y, z + 0.20), 0.038, 0.014)
    # 小さな筒のならび
    for i in range(3):
        for j in range(2):
            x, y = 0.36 + 0.045 * j, 0.02 + 0.045 * i
            m.cylinder('silver', (x, y, z), (x, y, z + 0.09), 0.016, sides=10)
    # 台のふちの手すり形の部品
    for a in (150, 270):
        p = polar(0.40, a, z)
        obox('silver', p + np.array((0, 0, 0.012)), (0.05, 0.28, 0.024), a)
    m.cylinder('silver', (0.02, -0.22, z), (0.02, -0.22, z + 0.05), 0.03, sides=10)
    m.box('skin_dark', (-0.02, -0.38, z + 0.01), (0.16, 0.08, 0.02))


def bridle():
    """パラシュートへのびる3本のつり索（上は画面の外へ）。"""
    top = np.array((0, 0, 1.75))
    for a in (30, 150, 270):
        foot = polar(0.47, a, Z_DECK)
        m.cylinder('silver', foot, foot + np.array((0, 0, 0.06)), 0.03, 0.018, sides=10)
        m.cylinder('line', foot + np.array((0, 0, 0.06)), top, 0.009, sides=6, cap=False)
    m.cylinder('line', top, top + np.array((0, 0, 1.6)), 0.012, sides=6, cap=False)
    m.cylinder('silver', top - np.array((0, 0, 0.03)), top + np.array((0, 0, 0.05)), 0.025, sides=8)


def main():
    for part in (body, side_parts, top_parts, bridle):
        part()
    m.write_glb(sys.argv[1])


if __name__ == '__main__':
    main()
