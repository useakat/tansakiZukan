#!/usr/bin/env python3
"""「はやぶさ」（初代）の自作3Dモデルを作る。

使い方: python3 scripts/model_hayabusa.py <出力.glb>

形は、公式の諸元と機器の配置図を資料にして、部品を組み立てたもの。画像は貼っていない。
座標（m）：x はイオンエンジンの側が +、y は太陽電池パドルの左右、z は高利得アンテナの側が +。

公式の値：本体 1.6 × 1.1 × 1.0 m、パドルの端から端まで約 5.7 m（JAXA）、約 6 m（ISAS）。
推定：3辺の向きの割り当て、アンテナの直径、パドル1枚の大きさ、各機器の位置と大きさ。
"""
import json
import math
import struct
import sys

import numpy as np

COLORS = {  # 色, 金属っぽさ, ざらつき
    'gold': ((0.80, 0.56, 0.14), 0.35, 0.45),
    'gold_dark': ((0.45, 0.30, 0.07), 0.35, 0.5),
    'white': ((0.86, 0.86, 0.82), 0.0, 0.7),
    'panel': ((0.012, 0.045, 0.20), 0.0, 0.95),
    'grid': ((0.08, 0.20, 0.50), 0.0, 0.95),
    'silver': ((0.52, 0.54, 0.58), 0.4, 0.45),
    'gray': ((0.20, 0.21, 0.23), 0.1, 0.7),
    'black': ((0.015, 0.015, 0.02), 0.0, 0.8),
}
TRIANGLES = {name: [] for name in COLORS}

BODY_X, BODY_Y, BODY_Z = 1.6, 1.0, 1.1


def tri(color, a, b, c):
    TRIANGLES[color].append((a, b, c))


def quad(color, a, b, c, d):
    tri(color, a, b, c)
    tri(color, a, c, d)


def box(color, center, size):
    c, h = np.array(center, float), np.array(size, float) / 2
    p = [c + h * np.array((sx, sy, sz)) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    for i, j, k, l in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        quad(color, p[i], p[j], p[k], p[l])


def cylinder(color, start, end, r0, r1=None, sides=20, cap=True):
    a, b = np.array(start, float), np.array(end, float)
    r1 = r0 if r1 is None else r1
    axis = (b - a) / np.linalg.norm(b - a)
    u = np.cross(axis, (0, 0, 1) if abs(axis[2]) < 0.9 else (1, 0, 0))
    u /= np.linalg.norm(u)
    v = np.cross(axis, u)
    ring = [math.cos(t) * u + math.sin(t) * v for t in np.linspace(0, 2 * math.pi, sides + 1)]
    for p, q in zip(ring, ring[1:]):
        quad(color, a + p * r0, a + q * r0, b + q * r1, b + p * r1)
        if cap:
            tri(color, a, a + q * r0, a + p * r0)
            tri(color, b, b + p * r1, b + q * r1)


def dish(color, center, radius, depth, sides=40, rings=8):
    cx, cy, cz = center

    def point(i, j):
        r, t = radius * i / rings, 2 * math.pi * j / sides
        return np.array((cx + r * math.cos(t), cy + r * math.sin(t), cz + depth * (i / rings) ** 2))

    for i in range(rings):
        for j in range(sides):
            quad(color, point(i, j), point(i + 1, j), point(i + 1, j + 1), point(i, j + 1))
    for j in range(sides):
        cylinder('silver', point(rings, j), point(rings, j + 1), 0.018, sides=6, cap=False)


def body():
    box('gold', (0, 0, BODY_Z / 2), (BODY_X, BODY_Y, BODY_Z))
    for sx in (-1, 1):
        for sy in (-1, 1):
            box('gold_dark', (sx * BODY_X / 2, sy * BODY_Y / 2, BODY_Z / 2), (0.05, 0.05, BODY_Z + 0.04))
    # 側面の放熱面
    for sy in (-1, 1):
        y = sy * (BODY_Y / 2 + 0.008)
        for x, z, w, h in ((-0.55, 0.62, 0.34, 0.62), (-0.12, 0.72, 0.36, 0.40), (0.34, 0.62, 0.42, 0.60), (-0.12, 0.28, 0.36, 0.30)):
            box('silver', (x, y, z), (w, 0.012, h))
            box('gray', (x, y + sy * 0.008, z), (w - 0.06, 0.008, h - 0.06))


def paddles():
    z = BODY_Z + 0.02
    width, length, gap = 1.5, 1.1, 0.05
    for sy in (-1, 1):
        for x in (-0.45, 0.45):  # 本体とパドルをつなぐ棒
            cylinder('silver', (x, sy * BODY_Y / 2, z), (x, sy * 1.35, z), 0.025, sides=8)
        cy = sy * (1.35 + width / 2)
        for k in (-1, 0, 1):
            cx = k * (length + gap)
            box('silver', (cx, cy, z), (length, width, 0.03))
            box('panel', (cx, cy, z), (length - 0.04, width - 0.04, 0.04))
            for i in range(1, 4):
                box('grid', (cx - length / 2 + i * length / 4, cy, z + 0.021), (0.012, width - 0.06, 0.004))
            for i in range(1, 8):
                box('grid', (cx, cy - width / 2 + i * width / 8, z + 0.021), (length - 0.06, 0.008, 0.004))


def antenna():
    cylinder('gold_dark', (0, 0, BODY_Z), (0, 0, BODY_Z + 0.16), 0.22, 0.16)
    z = BODY_Z + 0.16
    dish('white', (0, 0, z), 0.78, 0.22)
    apex = np.array((0, 0, z + 0.82))
    for deg in (90, 210, 330):
        t = math.radians(deg)
        cylinder('gold', (0.62 * math.cos(t), 0.62 * math.sin(t), z + 0.14), apex, 0.022, sides=8)
    cylinder('silver', apex - (0, 0, 0.09), apex + (0, 0, 0.01), 0.11, 0.07)  # 副反射鏡
    box('gray', apex + (0, 0, 0.06), (0.18, 0.14, 0.09))  # サンセンサ
    cylinder('silver', apex + (0, 0, 0.10), apex + (0, 0, 0.19), 0.045, 0.02)  # 低利得アンテナ


def ion_engines():
    x = BODY_X / 2
    box('black', (x + 0.025, 0, 0.55), (0.05, 0.84, 0.86))
    for dy in (-0.19, 0.19):
        for dz in (-0.19, 0.19):
            c = (x + 0.05, dy, 0.55 + dz)
            cylinder('silver', c, (x + 0.17, dy, 0.55 + dz), 0.155)
            cylinder('gray', (x + 0.17, dy, 0.55 + dz), (x + 0.175, dy, 0.55 + dz), 0.105)


def underside():
    # 再突入カプセル（イオンエンジンと反対の面）
    x = -BODY_X / 2
    cylinder('gold_dark', (x, 0, 0.36), (x - 0.07, 0, 0.36), 0.25)
    cylinder('gold', (x - 0.07, 0, 0.36), (x - 0.15, 0, 0.36), 0.22, 0.14)
    cylinder('gold', (x - 0.15, 0, 0.36), (x - 0.18, 0, 0.36), 0.14, 0.02)
    # サンプル採取装置
    sx = -0.32
    cylinder('silver', (sx, 0, 0), (sx, 0, -0.10), 0.16)
    cylinder('gray', (sx, 0, -0.10), (sx, 0, -0.72), 0.085)
    for z in np.linspace(-0.18, -0.64, 7):
        cylinder('silver', (sx, 0, z), (sx, 0, z - 0.025), 0.11)
    cylinder('silver', (sx, 0, -0.72), (sx, 0, -0.92), 0.10, 0.20)
    cylinder('black', (sx, 0, -0.92), (sx, 0, -0.925), 0.14)
    # 下面の輪（ロケットとの結合部）と、その内側の機器
    ring = [np.array((0.25 + 0.42 * math.cos(t), 0.42 * math.sin(t), -0.03)) for t in np.linspace(0, 2 * math.pi, 33)]
    for a, b in zip(ring, ring[1:]):
        cylinder('black', a, b, 0.04, sides=8)
    for x, y in ((0.12, -0.14), (0.38, -0.12), (0.22, 0.12), (0.44, 0.14)):
        cylinder('silver', (x, y, 0), (x, y, -0.07), 0.065)
    box('gray', (-0.62, 0.3, -0.04), (0.18, 0.16, 0.08))
    box('gray', (-0.62, -0.3, -0.04), (0.14, 0.14, 0.08))


def thrusters():
    """化学推進の小さな噴射口 12 基（位置は推定）。"""
    spots = [(sx, sy, sz) for sx in (-1, 1) for sy in (-1, 1) for sz in (0, 1)]
    spots += [(sx, sy, 0.5) for sx in (-1, 1) for sy in (-1, 1)]
    for sx, sy, sz in spots:
        a = np.array((sx * BODY_X / 2, sy * BODY_Y / 2, 0.06 + sz * (BODY_Z - 0.12)))
        out = np.array((sx * 0.6, sy * 0.6, (sz - 0.5) * 0.8))
        out /= np.linalg.norm(out)
        cylinder('silver', a, a + out * 0.09, 0.025, sides=8)
        cylinder('gray', a + out * 0.09, a + out * 0.14, 0.022, 0.045, sides=8)


def write_glb(path):
    chunks, views, accessors, primitives, materials = [], [], [], [], []
    offset = 0
    for name, triangles in TRIANGLES.items():
        if not triangles:
            continue
        # glTF は y が上。(x, y, z) → (x, z, -y)
        pos = np.array(triangles, np.float32).reshape(-1, 3)[:, (0, 2, 1)] * np.array((1, 1, -1), np.float32)
        t = pos.reshape(-1, 3, 3)
        normal = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-9)
        normal = np.repeat(normal, 3, axis=0).astype(np.float32)
        ids = []
        for data in (pos, normal):
            raw = data.astype(np.float32).tobytes()
            views.append({'buffer': 0, 'byteOffset': offset, 'byteLength': len(raw), 'target': 34962})
            accessor = {'bufferView': len(views) - 1, 'componentType': 5126, 'count': len(data), 'type': 'VEC3'}
            if not ids:
                accessor.update(min=data.min(axis=0).tolist(), max=data.max(axis=0).tolist())
            accessors.append(accessor)
            ids.append(len(accessors) - 1)
            chunks.append(raw)
            offset += len(raw)
        color, metallic, rough = COLORS[name]
        materials.append({'name': name, 'doubleSided': True, 'pbrMetallicRoughness': {
            'baseColorFactor': [*color, 1], 'metallicFactor': metallic, 'roughnessFactor': rough}})
        primitives.append({'attributes': {'POSITION': ids[0], 'NORMAL': ids[1]}, 'material': len(materials) - 1})
    doc = {'asset': {'version': '2.0', 'generator': 'tansakiZukan'}, 'scene': 0, 'scenes': [{'nodes': [0]}],
           'nodes': [{'mesh': 0, 'name': 'hayabusa'}], 'meshes': [{'primitives': primitives}], 'materials': materials,
           'accessors': accessors, 'bufferViews': views, 'buffers': [{'byteLength': offset}]}
    head = json.dumps(doc).encode()
    head += b' ' * (-len(head) % 4)
    blob = b''.join(chunks)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(head) + 8 + len(blob)))
        f.write(struct.pack('<II', len(head), 0x4E4F534A) + head)
        f.write(struct.pack('<II', len(blob), 0x004E4942) + blob)


def main():
    for part in (body, paddles, antenna, ion_engines, underside, thrusters):
        part()
    write_glb(sys.argv[1])


if __name__ == '__main__':
    main()
