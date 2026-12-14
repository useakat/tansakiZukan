#!/usr/bin/env python3
"""公式ページを取得し、本文テキストを outputs/pages/ に保存する。

使い方:
    python3 scripts/fetch_official.py <URL> [<URL> ...]

- robots.txt で禁止されたパスは取得しない。
- 複数 URL を渡したときは 3 秒ずつ間隔を空ける。
- 保存するのは本文テキストだけ。事実（日付・数値・名称）の確認に使い、文章は転載しない。
"""
import html
import re
import sys
import time
import urllib.robotparser
from pathlib import Path
from urllib.parse import urlparse

import requests

UA = "Mozilla/5.0 (compatible; zukan-fetch/0.1)"
ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "outputs" / "pages"
INTERVAL_SEC = 3
# これより短い本文は、ページが移動・削除されて案内文だけが返っている可能性が高い
MIN_TEXT_CHARS = 500
BLOCK_TAGS = r"tr|p|div|li|h\d|dd|dt|th|td|section|article|br"


def allowed_by_robots(url: str) -> bool:
    """robots.txt を確認する。robots.txt が無い・読めない場合は許可とみなす。"""
    parts = urlparse(url)
    robots_url = f"{parts.scheme}://{parts.netloc}/robots.txt"
    try:
        res = requests.get(robots_url, headers={"User-Agent": UA}, timeout=15)
    except requests.RequestException:
        return True
    if res.status_code != 200:
        return True
    parser = urllib.robotparser.RobotFileParser()
    parser.parse(res.text.splitlines())
    return parser.can_fetch(UA, url)


def to_text(page: str) -> str:
    """HTML から本文テキストを取り出す。<main> があればその中だけを使う。"""
    main = re.search(r"<main\b.*?</main>", page, re.S | re.I)
    body = main.group(0) if main else page
    body = re.sub(r"<(script|style|svg|noscript)\b.*?</\1>", "", body, flags=re.S | re.I)
    body = re.sub(rf"</?(?:{BLOCK_TAGS})\b[^>]*>", "\n", body, flags=re.I)
    body = re.sub(r"<[^>]+>", " ", body)
    body = html.unescape(body)
    body = re.sub(r"[ \t\xa0　]+", " ", body)
    lines = [line.strip() for line in body.splitlines()]
    return "\n".join(line for line in lines if line)


def out_path(url: str) -> Path:
    parts = urlparse(url)
    slug = re.sub(r"[^A-Za-z0-9._-]+", "_", parts.path.strip("/")) or "index"
    return OUT_DIR / f"{parts.netloc}__{slug[:120]}.txt"


def fetch(url: str) -> Path | None:
    if not allowed_by_robots(url):
        print(f"SKIP  robots.txt で禁止: {url}")
        return None
    try:
        res = requests.get(url, headers={"User-Agent": UA}, timeout=30)
    except requests.RequestException as err:
        print(f"FAIL  {url} ({err.__class__.__name__})")
        return None
    if res.status_code != 200:
        print(f"FAIL  {url} (HTTP {res.status_code})")
        return None
    # Shift_JIS など、ヘッダーに文字コードが無いページは中身から推定する
    if "charset" not in res.headers.get("content-type", "").lower():
        res.encoding = res.apparent_encoding
    text = to_text(res.text)
    if len(text) < MIN_TEXT_CHARS:
        print(f"FAIL  {url} (本文が {len(text)}字しかない。URL が違うか、ページが移動した可能性)")
        return None
    path = out_path(res.url)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"# 取得元: {res.url}\n# 取得日: {time.strftime('%Y-%m-%d')}\n\n{text}\n", encoding="utf-8")
    print(f"OK    {url}\n      -> {path.relative_to(ROOT)} ({len(text)}字)")
    return path


def main() -> int:
    urls = sys.argv[1:]
    if not urls:
        print(__doc__)
        return 2
    failed = 0
    for i, url in enumerate(urls):
        if i:
            time.sleep(INTERVAL_SEC)
        if fetch(url) is None:
            failed += 1
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
