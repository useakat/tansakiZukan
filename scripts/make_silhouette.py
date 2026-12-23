#!/usr/bin/env python3
"""3Dモデル（.glb）を真横から平行投影して、大きさ比べ用のシルエット（SVG）を作る。

使い方:
  python3 scripts/make_silhouette.py <モデル.glb> <id> [--view z+] [--box X0,X1,Y0,Y1] [--preview 出力.png]

  <id>       機体 ID。site/src/silhouettes/<id>.svg に書き出す（既にあれば上書きする）
  --view     見る向き。z+ / z- / x+ / x-（モデルの Y を上とする。既定は z+）
  --box      残す範囲（モデルの単位。横の最小,横の最大,縦の最小,縦の最大）。
             この範囲からはみ出す三角形は除く。長いブームやアンテナなど、公式の寸法に入らない部品を外すのに使う
  --skip     除く部品名（カンマ区切り）。モデルに混じっている補助の箱などを外すのに使う
  --preview  輪郭を取る前の白黒画像を保存する（目で確かめる用）
  --info     モデルの大きさと部品ごとの範囲を表示するだけで、SVG は作らない

前提:
  - モデルの単位はメートルとみなし、SVG の viewBox は cm で書く。単位がちがうモデルは --scale で倍率を指定する
  - 3Dモデルの利用条件とクレジットは、別途 database/spacecraft/<id>.yaml の image.silhouette に記録する

標準ライブラリと numpy・Pillow だけを使う。
"""
import argparse
import json
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "site" / "src" / "silhouettes"
PX_PER_M = 200       # 輪郭を取るときの解像度（1m あたりのピクセル数）
MIN_AREA_PX = 40     # これより小さい穴・かけらは捨てる（1cm 角ほど）
SIMPLIFY_PX = 1.6    # 輪郭を間引く許容幅（ピクセル）

COMPONENT = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def load_glb(path: Path):
    data = path.read_bytes()
    magic, _version, length = struct.unpack("<4sII", data[:12])
    if magic != b"glTF":
        sys.exit(f"glb ではない: {path}")
    offset, doc, binary = 12, None, None
    while offset < length:
        size, kind = struct.unpack("<I4s", data[offset:offset + 8])
        chunk = data[offset + 8:offset + 8 + size]
        offset += 8 + size
        if kind == b"JSON":
            doc = json.loads(chunk)
        elif kind.startswith(b"BIN"):
            binary = chunk
    return doc, binary


def read_accessor(doc, binary, index):
    acc = doc["accessors"][index]
    view = doc["bufferViews"][acc["bufferView"]]
    dtype = np.dtype(COMPONENT[acc["componentType"]])
    width = WIDTH[acc["type"]]
    start = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
    stride = view.get("byteStride")
    if stride and stride != dtype.itemsize * width:
        raw = np.frombuffer(binary, dtype=np.uint8, count=stride * acc["count"], offset=start).reshape(acc["count"], stride)
        return raw[:, :dtype.itemsize * width].copy().view(dtype).reshape(acc["count"], width)
    return np.frombuffer(binary, dtype=dtype, count=acc["count"] * width, offset=start).reshape(acc["count"], width)


def node_matrix(node):
    if "matrix" in node:
        return np.array(node["matrix"], dtype=float).reshape(4, 4).T
    x, y, z, w = node.get("rotation", [0, 0, 0, 1])
    rot = np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ])
    mat = np.eye(4)
    mat[:3, :3] = rot * np.array(node.get("scale", [1, 1, 1]))
    mat[:3, 3] = node.get("translation", [0, 0, 0])
    return mat


def load_triangles(path: Path):
    """[(部品名, 三角形の配列 N×3×3)] をワールド座標で返す。"""
    doc, binary = load_glb(path)
    parts = []

    def walk(index, parent):
        node = doc["nodes"][index]
        mat = parent @ node_matrix(node)
        if "mesh" in node:
            for prim in doc["meshes"][node["mesh"]]["primitives"]:
                if prim.get("mode", 4) != 4:
                    continue
                pos = read_accessor(doc, binary, prim["attributes"]["POSITION"]).astype(float)
                if "indices" in prim:
                    idx = read_accessor(doc, binary, prim["indices"]).reshape(-1, 3)
                else:
                    idx = np.arange(len(pos)).reshape(-1, 3)
                world = (np.c_[pos, np.ones(len(pos))] @ mat.T)[:, :3]
                parts.append((node.get("name", ""), world[idx]))
        for child in node.get("children", []):
            walk(child, mat)

    for root in doc["scenes"][doc.get("scene", 0)]["nodes"]:
        walk(root, np.eye(4))
    return parts


def trace_loops(mask: np.ndarray):
    """白黒の画像から、塗られた部分の境界を閉じた折れ線の集まりとして取り出す。"""
    padded = np.pad(mask, 1)
    rows, cols = np.nonzero(mask)
    edges = {}

    def add(cond, start, end):
        for x0, y0, x1, y1 in zip(start[0][cond], start[1][cond], end[0][cond], end[1][cond]):
            edges.setdefault((int(x0), int(y0)), []).append((int(x1), int(y1)))

    add(~padded[rows, cols + 1], (cols, rows), (cols + 1, rows))              # 上が空
    add(~padded[rows + 1, cols + 2], (cols + 1, rows), (cols + 1, rows + 1))  # 右が空
    add(~padded[rows + 2, cols + 1], (cols + 1, rows + 1), (cols, rows + 1))  # 下が空
    add(~padded[rows + 1, cols], (cols, rows + 1), (cols, rows))              # 左が空
    loops = []
    while edges:
        start = next(iter(edges))
        current, loop = start, [start]
        while True:
            following = edges[current].pop()
            if not edges[current]:
                del edges[current]
            if following == start:
                break
            loop.append(following)
            current = following
        loops.append(np.array(loop, dtype=float))
    return loops


def loop_area(points):
    x, y = points[:, 0], points[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def simplify(points, tolerance):
    """折れ線の点を間引く（Ramer–Douglas–Peucker 法）。"""
    keep = np.zeros(len(points), dtype=bool)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        first, last = stack.pop()
        if last - first < 2:
            continue
        a, b = points[first], points[last]
        seg = b - a
        norm = np.hypot(*seg)
        mid = points[first + 1:last]
        if norm:
            dist = np.abs(seg[0] * (mid[:, 1] - a[1]) - seg[1] * (mid[:, 0] - a[0])) / norm
        else:
            dist = np.hypot(mid[:, 0] - a[0], mid[:, 1] - a[1])
        worst = int(dist.argmax())
        if dist[worst] > tolerance:
            split = first + 1 + worst
            keep[split] = True
            stack += [(first, split), (split, last)]
    return points[keep]


def main():
    parser = argparse.ArgumentParser(description="3Dモデル（.glb）からシルエットの SVG を作る")
    parser.add_argument("glb", type=Path)
    parser.add_argument("id", nargs="?")
    parser.add_argument("--view", default="z+", choices=["z+", "z-", "x+", "x-"])
    parser.add_argument("--box")
    parser.add_argument("--scale", type=float, default=1.0, help="モデルの単位をメートルに直す倍率")
    parser.add_argument("--skip", default="", help="除く部品名（カンマ区切り。--info で名前を確かめる）")
    parser.add_argument("--preview", type=Path)
    parser.add_argument("--info", action="store_true")
    args = parser.parse_args()

    parts = [(name, tris * args.scale) for name, tris in load_triangles(args.glb)]
    if args.info:
        for name, tris in parts:
            verts = tris.reshape(-1, 3)
            print(f"{name:20s} 三角形 {len(tris):6d}  最小 {verts.min(0).round(2)}  最大 {verts.max(0).round(2)}  大きさ {(verts.max(0) - verts.min(0)).round(2)}")
        return
    if not args.id:
        sys.exit("機体 ID を指定する（--info のときは不要）")

    skip = {name for name in args.skip.split(",") if name}
    tris = np.concatenate([tris for name, tris in parts if name not in skip])
    axis = 0 if args.view[0] == "z" else 2
    sign = 1 if args.view[1] == "+" else -1
    across, up = tris[:, :, axis] * sign, tris[:, :, 1]
    if args.box:
        x0, x1, y0, y1 = (float(value) for value in args.box.split(","))
        keep = (across.min(1) >= x0) & (across.max(1) <= x1) & (up.min(1) >= y0) & (up.max(1) <= y1)
        print(f"範囲の外にはみ出す三角形を除いた: {len(tris)} → {int(keep.sum())}")
        across, up = across[keep], up[keep]
    left, right, bottom, top = across.min(), across.max(), up.min(), up.max()

    size = (int(np.ceil((right - left) * PX_PER_M)) + 2, int(np.ceil((top - bottom) * PX_PER_M)) + 2)
    image = Image.new("L", size, 0)
    draw = ImageDraw.Draw(image)
    for tri_x, tri_y in zip(across, up):
        draw.polygon([((x - left) * PX_PER_M + 1, (top - y) * PX_PER_M + 1) for x, y in zip(tri_x, tri_y)], fill=255, outline=255)
    if args.preview:
        image.save(args.preview)

    paths, points = [], 0
    for loop in trace_loops(np.array(image) > 127):
        if loop_area(loop) < MIN_AREA_PX:
            continue
        loop = np.roll(loop, -int(np.argmax(loop[:, 0] + loop[:, 1])), axis=0)
        half = len(loop) // 2
        reduced = np.vstack([simplify(loop[:half + 1], SIMPLIFY_PX)[:-1], simplify(np.vstack([loop[half:], loop[:1]]), SIMPLIFY_PX)[:-1]])
        if len(reduced) < 3:
            continue
        points += len(reduced)
        cm = (reduced - 1) * (100 / PX_PER_M)
        paths.append("M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in cm) + "Z")

    width_cm, height_cm = (right - left) * 100, (top - bottom) * 100
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"{args.id}.svg"
    out.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width_cm:.1f} {height_cm:.1f}">\n'
        f'  <!-- {args.id} のシルエット。単位は cm。3Dモデル（{args.glb.name}）を {args.view} の向きから平行投影して輪郭を取った。'
        f'{" 範囲 " + args.box + " の外にはみ出す部品は除いた。" if args.box else ""}出どころは database/spacecraft/{args.id}.yaml の image.silhouette を参照。 -->\n'
        f'  <path fill-rule="evenodd" d="{"".join(paths)}"/>\n</svg>\n',
        encoding="utf-8",
    )
    print(f"OK  {out.relative_to(ROOT)}（幅 {width_cm / 100:.2f}m、高さ {height_cm / 100:.2f}m、輪郭 {len(paths)}本、点 {points}個）")


if __name__ == "__main__":
    main()
