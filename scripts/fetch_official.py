#!/usr/bin/env python3
"""公式ページを取得し、本文テキストを outputs/pages/ に保存する。

使い方:
    python3 scripts/fetch_official.py <URL> [<URL> ...]

- robots.txt で禁止されたパスは取得しない。
- 複数 URL を渡したときは 3 秒ずつ間隔を空ける。
- PDF は pdftotext で本文に直す。
- 保存するのは本文テキストだけ。事実（日付・数値・名称）の確認に使い、文章は転載しない。
"""
import html
import re
import subprocess
import sys
import time
import urllib.robotparser
from pathlib import Path
from urllib.parse import urlparse

UA = "Mozilla/5.0 (compatible; zukan-fetch/0.1)"
ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "outputs" / "pages"
INTERVAL_SEC = 3
TOTAL_TIMEOUT_SEC = 40
# これより短い本文は、ページが移動・削除されて案内文だけが返っている可能性が高い
MIN_TEXT_CHARS = 500
BLOCK_TAGS = r"tr|p|div|li|h\d|dd|dt|th|td|section|article|br"


def http_get(url: str) -> tuple[int, str, bytes]:
    """(HTTP ステータス, 最終 URL, 本体) を返す。接続できなければステータスは 0。

    curl を使うのは、Python の requests だと応答が返らないサイト（jpl.nasa.gov、
    pbs.org など）があり、curl なら全体の制限時間も確実に効くため。"""
    command = [
        "curl", "--silent", "--location", "--max-time", str(TOTAL_TIMEOUT_SEC),
        "--user-agent", UA, "--write-out", "\n%{http_code} %{url_effective}", "--", url,
    ]
    result = subprocess.run(command, capture_output=True, check=False)
    if result.returncode != 0:
        return 0, url, b""
    body, _, tail = result.stdout.rpartition(b"\n")
    status, _, final_url = tail.decode("ascii", "replace").partition(" ")
    return int(status or 0), final_url or url, body


def decode(body: bytes) -> str:
    """文字コードを判定して文字列にする。古い JAXA のページは Shift_JIS。"""
    declared = re.search(rb"charset=[\"']?([A-Za-z0-9_-]+)", body[:4096])
    candidates = ([declared.group(1).decode("ascii")] if declared else []) + ["utf-8", "cp932", "euc_jp"]
    for encoding in candidates:
        try:
            return body.decode(encoding)
        except (UnicodeDecodeError, LookupError):
            continue
    return body.decode("utf-8", errors="replace")


def allowed_by_robots(url: str) -> bool:
    """robots.txt を確認する。robots.txt が無い・読めない場合は許可とみなす。"""
    parts = urlparse(url)
    status, _, body = http_get(f"{parts.scheme}://{parts.netloc}/robots.txt")
    if status != 200:
        return True
    parser = urllib.robotparser.RobotFileParser()
    parser.parse(decode(body).splitlines())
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
    """保存先。?id=… のような問い合わせ部分も名前に入れる（NSSDCA のように、
    同じパスで ?id= だけが違うページが、同じ名前で上書きされるのを防ぐ）。"""
    parts = urlparse(url)
    slug = re.sub(r"[^A-Za-z0-9._-]+", "_", parts.path.strip("/")) or "index"
    query = re.sub(r"[^A-Za-z0-9._-]+", "_", parts.query).strip("_")
    name = slug[:120] + (f"__{query[:60]}" if query else "")
    return OUT_DIR / f"{parts.netloc}__{name}.txt"


def pdf_to_text(body: bytes) -> str | None:
    """PDF を本文テキストにする。pdftotext（poppler-utils）が無ければ None。"""
    try:
        result = subprocess.run(["pdftotext", "-layout", "-", "-"], input=body, capture_output=True, check=False)
    except FileNotFoundError:
        return None
    if result.returncode != 0:
        return None
    return result.stdout.decode("utf-8", errors="replace").strip()


def fetch(url: str) -> Path | None:
    if not allowed_by_robots(url):
        print(f"SKIP  robots.txt で禁止: {url}")
        return None
    status, final_url, body = http_get(url)
    if status != 200:
        reason = f"HTTP {status}" if status else "接続できない・時間切れ"
        print(f"FAIL  {url} ({reason})")
        return None
    if body[:5] == b"%PDF-":
        text = pdf_to_text(body)
        if text is None:
            print(f"FAIL  {url} (PDF を本文に直せない。pdftotext が必要)")
            return None
    else:
        text = to_text(decode(body))
    if len(text) < MIN_TEXT_CHARS:
        print(f"FAIL  {url} (本文が {len(text)}字しかない。URL が違うか、ページが移動した可能性)")
        return None
    path = out_path(final_url)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"# 取得元: {final_url}\n# 取得日: {time.strftime('%Y-%m-%d')}\n\n{text}\n", encoding="utf-8")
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
