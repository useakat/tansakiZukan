#!/usr/bin/env python3
"""図鑑データに書かれた URL が実在するか（HTTP 200 を返すか）を確認する。

使い方:
    python3 scripts/check_links.py            # 全機体
    python3 scripts/check_links.py hayabusa2  # ID またはファイルパスを指定

対象は sources、links（note / articles / books / movies）、image の source_url。
確認するのは「ページがあること」だけ。内容が機体と関係するかは人か AI が読んで判断する。
リンク切れや時間切れが1件でもあれば終了コード 1。
"""
import subprocess
import sys
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "database" / "spacecraft"
# 書店や配信サービスは既定の UA を拒否することがあるため、ブラウザ相当の UA を使う
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
INTERVAL_SEC = 1
TOTAL_TIMEOUT_SEC = 30


def collect_urls(data: dict) -> list[tuple[str, str]]:
    """(場所, URL) の一覧を返す。"""
    found = []
    for key, src in (data.get("sources") or {}).items():
        found.append((f"sources.{key}", src.get("url")))
    for kind, items in (data.get("links") or {}).items():
        for i, link in enumerate(items or []):
            found.append((f"links.{kind}[{i}]", link.get("url")))
    image = data.get("image") or {}
    pictures = ([image["main"]] if image.get("main") else []) + (image.get("gallery") or [])
    for i, picture in enumerate(pictures):
        found.append((f"image[{i}]", picture.get("source_url")))
    for i, item in enumerate((data.get("copy") or {}).get("achievements") or []):
        if item.get("image"):
            found.append((f"copy.achievements[{i}].image", item["image"].get("source_url")))
    return [(where, url) for where, url in found if url]


def status_of(url: str) -> str:
    """HTTP ステータスを返す。curl を使うのは、Python の requests だと応答が
    返らないサイト（pbs.org など）があり、curl なら全体の制限時間も確実に効くため。"""
    command = [
        "curl", "--silent", "--location", "--output", "/dev/null",
        "--max-time", str(TOTAL_TIMEOUT_SEC), "--user-agent", UA,
        "--write-out", "%{http_code}", "--", url,
    ]
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode == 28:
        return "時間切れ"
    if result.returncode != 0:
        return f"接続失敗({result.returncode})"
    return result.stdout.strip()


def resolve(arg: str) -> Path:
    path = Path(arg)
    return path if path.suffix == ".yaml" else DATA_DIR / f"{arg}.yaml"


def main() -> int:
    targets = [resolve(a) for a in sys.argv[1:]] or sorted(DATA_DIR.glob("*.yaml"))
    cache: dict[str, str] = {}
    broken = 0
    for path in targets:
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        print(path.stem)
        for where, url in collect_urls(data):
            if url not in cache:
                if cache:
                    time.sleep(INTERVAL_SEC)
                cache[url] = status_of(url)
            status = cache[url]
            ok = status == "200"
            broken += 0 if ok else 1
            print(f"  {'OK' if ok else 'NG'}  {status:<5} {where:<20} {url}", flush=True)
    print(f"\nリンク切れ・確認不能: {broken}件", flush=True)
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
