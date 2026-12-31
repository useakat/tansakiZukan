#!/usr/bin/env python3
"""機体の画像を、形を変えずにドット絵にする。

使い方: python3 scripts/pixelate.py <設定.json> <出力.png>

設定（座標はすべて元の画像のピクセル）:
  source   元の画像（設定ファイルからの相対パス）
  polygons 機体の輪郭。多角形のならび
  lines    細い部品。[x1, y1, x2, y2, 太さ]
  circles  丸い部品。[x, y, 半径]
  planet   背景に残す天体（任意）。[x, y, 半径]
  size     ドット絵の一辺（ドット数）
  scale    出力の拡大率
  colors   機体の色の数

元の画像が透過 PNG で polygons が無いときは、透けていない所を機体とする。
"""
import json
import random
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter

SKY_TOP, SKY_BOTTOM = (13, 20, 38), (44, 30, 66)
OUTLINE = (6, 8, 18)


def craft_mask(conf, size):
    mask = Image.new('L', size, 0)
    draw = ImageDraw.Draw(mask)
    for poly in conf.get('polygons', []):
        draw.polygon([tuple(p) for p in poly], fill=255)
    for x1, y1, x2, y2, width in conf.get('lines', []):
        draw.line((x1, y1, x2, y2), fill=255, width=width)
    for x, y, r in conf.get('circles', []):
        draw.ellipse((x - r, y - r, x + r, y + r), fill=255)
    return mask


def shrink(image, mask, box, size):
    """切り抜いて縮める。輪郭に元の背景の色が混ざらないように、機体の色だけで平均する。"""
    image, mask = image.crop(box), mask.crop(box)
    black = Image.new('RGB', image.size)
    pre = Image.composite(image, black, mask).resize(size, Image.BOX)
    alpha = mask.resize(size, Image.BOX)
    out = Image.new('RGB', size)
    for y in range(size[1]):
        for x in range(size[0]):
            a = alpha.getpixel((x, y))
            if a:
                out.putpixel((x, y), tuple(min(255, c * 255 // a) for c in pre.getpixel((x, y))))
    return out, alpha.point(lambda a: 255 if a >= 96 else 0)


def sky(size):
    rng = random.Random(1)
    image = Image.new('RGB', (size, size))
    bayer = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))
    steps = 7
    for y in range(size):
        for x in range(size):
            t = int((y / size) * steps + bayer[y % 4][x % 4] / 16) / steps
            image.putpixel((x, y), tuple(round(a + (b - a) * t) for a, b in zip(SKY_TOP, SKY_BOTTOM)))
    for _ in range(size * size // 450):
        image.putpixel((rng.randrange(size), rng.randrange(size)), rng.choice([(233, 228, 214), (150, 160, 200), (90, 100, 140)]))
    draw = ImageDraw.Draw(image)
    for _ in range(7):
        x, y = rng.randrange(8, size - 8), rng.randrange(8, size - 8)
        draw.line((x - 2, y, x + 2, y), fill=(200, 205, 230))
        draw.line((x, y - 2, x, y + 2), fill=(200, 205, 230))
        draw.point((x, y), fill=(255, 255, 255))
    return image


def quantize(image, colors):
    return image.quantize(colors=colors, method=Image.MEDIANCUT, dither=Image.NONE).convert('RGB')


def main():
    conf_path, out_path = Path(sys.argv[1]), Path(sys.argv[2])
    conf = json.loads(conf_path.read_text(encoding='utf-8'))
    original = Image.open(conf_path.parent / conf['source'])
    source = original.convert('RGB')
    mask = craft_mask(conf, source.size) if conf.get('polygons') else original.convert('RGBA').getchannel('A')
    size, planet = conf['size'], conf.get('planet')

    # 機体と天体が入る範囲を、まわりに余白を残して正方形に置く
    x0, y0, x1, y1 = mask.getbbox()
    if planet:
        px, py, pr = planet
        x0, y0, x1, y1 = min(x0, px - pr), min(y0, py - pr), max(x1, px + pr), max(y1, py + pr)
    side = round(max(x1 - x0, y1 - y0) * 1.08)
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    box = (cx - side // 2, cy - side // 2, cx - side // 2 + side, cy - side // 2 + side)

    canvas = sky(size)
    if planet:
        disc = craft_mask({'circles': [planet]}, source.size)
        earth, alpha = shrink(source, disc, box, (size, size))
        # 夜の側は空の色になじませる
        light = earth.convert('L').point(lambda v: 255 if v > 30 else 0)
        canvas.paste(quantize(earth, 16), (0, 0), ImageChops.multiply(alpha, light))

    craft, alpha = shrink(source, mask, box, (size, size))
    craft = ImageEnhance.Color(ImageEnhance.Brightness(craft).enhance(1.12)).enhance(1.2)
    craft = craft.filter(ImageFilter.UnsharpMask(radius=1, percent=90, threshold=2))
    edge = ImageChops.subtract(alpha.filter(ImageFilter.MaxFilter(3)), alpha)
    canvas.paste(OUTLINE, (0, 0), edge)
    canvas.paste(quantize(craft, conf.get('colors', 24)), (0, 0), alpha)

    scale = conf.get('scale', 5)
    canvas.resize((size * scale, size * scale), Image.NEAREST).save(out_path)


if __name__ == '__main__':
    main()
