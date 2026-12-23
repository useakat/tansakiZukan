#!/usr/bin/env python3
"""3Dモデル（.glb）の面を、図鑑データの image.model.parts[].region ごとに分け直す。

NASA などのモデルは、面が素材ごと（金色の断熱材、アルミなど）にしか分かれていない。
詳細ページで目印を押した部品だけ色を変えられるよう、region（箱の範囲）に入る面に
「part<番号>:<元の素材名>」という名前の素材を付けた .glb を作る。形と模様は変えない。

使い方:
  python3 scripts/split_model_parts.py <元の.glb> <機体ID> [--out 出力.glb]

出力の既定は site/public/models/<image.model.file>。元の .glb は書きかえない。
region を変えたら、元の .glb からもう一度実行する。
"""
import argparse, copy, json, struct, sys
import numpy as np, yaml
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import make_silhouette as ms  # glb の読み込みを共用する

ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
ap.add_argument('src', help='元の .glb')
ap.add_argument('id', help='機体ID')
ap.add_argument('--out', help='出力先（既定は site/public/models/<image.model.file>）')
args = ap.parse_args()
model = yaml.safe_load(open(ROOT / 'database' / 'spacecraft' / f'{args.id}.yaml', encoding='utf-8'))['image']['model']
parts = model.get('parts', [])
src = args.src
out = Path(args.out) if args.out else ROOT / 'site' / 'public' / 'models' / model['file']
if out.resolve() == Path(src).resolve():
    sys.exit('出力先が元のファイルと同じです。--out で別の場所を指定してください。')
doc, binary = ms.load_glb(Path(src))
orig = bytes(binary)
binary = bytearray(orig)

def add_indices(idx):
    while len(binary) % 4: binary.append(0)
    data = idx.astype('<u4').tobytes()
    doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(binary), 'byteLength': len(data), 'target': 34963})
    binary.extend(data)
    doc['accessors'].append({'bufferView': len(doc['bufferViews']) - 1, 'componentType': 5125, 'count': int(idx.size), 'type': 'SCALAR'})
    return len(doc['accessors']) - 1

clones = {}
def clone_material(k, mat):
    if (k, mat) not in clones:
        m = copy.deepcopy(doc['materials'][mat]); m['name'] = f"part{k}:{m.get('name', '')}"
        doc['materials'].append(m); clones[(k, mat)] = len(doc['materials']) - 1
    return clones[(k, mat)]

counts = [0] * len(parts)
def walk(index, parent):
    node = doc['nodes'][index]; mat = parent @ ms.node_matrix(node)
    if 'mesh' in node:
        prims = doc['meshes'][node['mesh']]['primitives']; new = []
        for prim in prims:
            if prim.get('mode', 4) != 4 or 'material' not in prim: new.append(prim); continue
            pos = ms.read_accessor(doc, orig, prim['attributes']['POSITION']).astype(float)
            idx = (ms.read_accessor(doc, orig, prim['indices']) if 'indices' in prim else np.arange(len(pos))).reshape(-1, 3)
            c = ((np.c_[pos, np.ones(len(pos))] @ mat.T)[:, :3])[idx].mean(1)
            owner = np.full(len(idx), -1)
            for k, part in enumerate(parts):
                for r in part.get('region', []):
                    if 'nodes' in r and node.get('name') not in r['nodes']: continue
                    x0, x1, y0, y1, z0, z1 = r['box']
                    m = (owner < 0) & (c[:, 0] >= x0) & (c[:, 0] <= x1) & (c[:, 1] >= y0) & (c[:, 1] <= y1) & (c[:, 2] >= z0) & (c[:, 2] <= z1)
                    owner[m] = k
            if (owner < 0).all(): new.append(prim); continue
            if (owner < 0).any():
                rest = dict(prim); rest['indices'] = add_indices(idx[owner < 0]); new.append(rest)
            for k in np.unique(owner[owner >= 0]):
                p2 = dict(prim); p2['indices'] = add_indices(idx[owner == k]); p2['material'] = clone_material(int(k), prim['material']); new.append(p2)
                counts[k] += int((owner == k).sum())
        doc['meshes'][node['mesh']]['primitives'] = new
    for child in node.get('children', []): walk(child, mat)
for root in doc['scenes'][doc.get('scene', 0)]['nodes']: walk(root, np.eye(4))

while len(binary) % 4: binary.append(0)
doc['buffers'][0]['byteLength'] = len(binary)
js = json.dumps(doc, separators=(',', ':')).encode()
js += b' ' * (-len(js) % 4)
with open(out, 'wb') as f:
    f.write(struct.pack('<4sII', b'glTF', 2, 12 + 8 + len(js) + 8 + len(binary)))
    f.write(struct.pack('<I4s', len(js), b'JSON')); f.write(js)
    f.write(struct.pack('<I4s', len(binary), b'BIN\x00')); f.write(binary)
for part, n in zip(parts, counts):
    print(f"{part['name']}: 三角形 {n}" + ('' if n or not part.get('region') else '  ← region に入る面がありません'))
print(f'保存: {out}')
