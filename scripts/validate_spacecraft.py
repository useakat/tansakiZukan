#!/usr/bin/env python3
"""図鑑データ（database/spacecraft/*.yaml）を docs/schema.md の規則で検査する。

使い方:
    python3 scripts/validate_spacecraft.py            # 全機体
    python3 scripts/validate_spacecraft.py hayabusa2  # ID またはファイルパスを指定

エラーが1件でもあれば終了コード 1。警告だけなら 0。
"""
import datetime
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "database" / "spacecraft"
# facts の項目名 → その id の定義ファイル
ENTITY_FILES = {
    "launch_vehicle": ROOT / "database" / "rockets.yaml",
    "launch_site": ROOT / "database" / "launch_sites.yaml",
}

STATUSES = {"draft", "reviewed"}
TYPES = {
    "flyby", "orbiter", "lander", "rover", "sample-return", "impactor", "atmospheric",
    "space-telescope", "earth-observation", "comms-nav", "tech-demo", "crewed",
}
STATES = {"active", "cruise", "ended", "partial", "failed", "lost"}
RELATIONS = {"direct", "tech", "idea", "sibling", "related", "carried"}
REQUIRED_FACTS = ["launch_date", "launch_vehicle", "launch_site", "destination"]
SUMMARY_MAX = 60
ONEPOINT_RANGE = (200, 400)
ID_PATTERN = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
PARTIAL_DATE = re.compile(r"^\d{4}(-\d{2})?$")


def is_date(value) -> bool:
    """日付（YYYY-MM-DD）か、年・年月だけの表記（YYYY / YYYY-MM）なら True。"""
    if isinstance(value, datetime.date):
        return True
    if isinstance(value, int):
        return 1900 <= value <= 2100
    return isinstance(value, str) and bool(PARTIAL_DATE.match(value))


def get_path(data: dict, dotted: str):
    """'copy.catchcopy' のようなパスをたどる。無ければ KeyError。"""
    node = data
    for key in dotted.split("."):
        node = node[key]
    return node


class Report:
    def __init__(self):
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, message: str):
        self.errors.append(message)

    def warn(self, message: str):
        self.warnings.append(message)


def check_sources(data: dict, rep: Report) -> set:
    sources = data.get("sources") or {}
    if not sources:
        rep.error("sources が空")
    for key, src in sources.items():
        for field in ("url", "title", "publisher", "official", "accessed"):
            if field not in src:
                rep.error(f"sources.{key} に {field} がない")
    if sources and not any(s.get("official") for s in sources.values()):
        rep.warn("公式の出典（official: true）が1つもない")
    return set(sources)


def load_entities() -> dict[str, set]:
    """ロケットと打ち上げ場所の、定義済み id の集合を返す。"""
    entities = {}
    for fact_name, path in ENTITY_FILES.items():
        entities[fact_name] = set(yaml.safe_load(path.read_text(encoding="utf-8")) or {})
    return entities


def check_entity_ids(facts: dict, rep: Report):
    for fact_name, known in load_entities().items():
        item = facts.get(fact_name)
        if not isinstance(item, dict):
            continue
        entity_id = item.get("id")
        if not entity_id:
            rep.warn(f"facts.{fact_name} に id がない（詳細ページへのリンクが出ない）")
        elif entity_id not in known:
            rep.error(f"facts.{fact_name} の id {entity_id} が {ENTITY_FILES[fact_name].name} にない")


def check_facts(data: dict, source_keys: set, rep: Report):
    facts = data.get("facts") or {}
    check_entity_ids(facts, rep)
    for name in REQUIRED_FACTS:
        if name not in facts:
            rep.warn(f"facts.{name} がない（公式で確認できなければ空欄でよい）")
    for name, item in facts.items():
        if not isinstance(item, dict) or "value" not in item or "source" not in item:
            rep.error(f"facts.{name} は value と source を持つ必要がある")
            continue
        if item["source"] not in source_keys:
            rep.error(f"facts.{name} の出典 {item['source']} が sources にない")
        if name.endswith("_date") and item["value"] is not None and not is_date(item["value"]):
            rep.error(f"facts.{name} の日付の形式が不正: {item['value']}")
    end = facts.get("end_date", {}).get("value") if isinstance(facts.get("end_date"), dict) else None
    state = data.get("state")
    if state in {"active", "cruise"} and end is not None:
        rep.error(f"state が {state} なのに end_date が入っている")
    if state in {"ended", "failed", "lost"} and end is None:
        rep.warn(f"state が {state} なのに end_date がない")


def check_events(data: dict, source_keys: set, rep: Report):
    for i, event in enumerate(data.get("events") or []):
        where = f"events[{i}]"
        if not is_date(event.get("date")):
            rep.error(f"{where} の日付の形式が不正: {event.get('date')}")
        if not event.get("label"):
            rep.error(f"{where} に label がない")
        if event.get("source") not in source_keys:
            rep.error(f"{where} の出典が sources にない")


def check_copy(data: dict, source_keys: set, rep: Report):
    copy = data.get("copy") or {}
    for field in ("catchcopy", "summary", "skills", "onepoint", "achievements"):
        if not copy.get(field):
            rep.error(f"copy.{field} がない")
    summary = copy.get("summary") or ""
    if len(summary) > SUMMARY_MAX:
        rep.error(f"copy.summary が {len(summary)}字（上限 {SUMMARY_MAX}字）")
    skills = copy.get("skills") or []
    if not 1 <= len(skills) <= 3:
        rep.error(f"copy.skills は1〜3個（現在 {len(skills)}個）")
    for i, skill in enumerate(skills):
        if not skill.get("name") or not skill.get("description"):
            rep.error(f"copy.skills[{i}] は name と description が必要")
    length = len((copy.get("onepoint") or "").replace("\n", ""))
    low, high = ONEPOINT_RANGE
    if copy.get("onepoint") and not low <= length <= high:
        rep.warn(f"copy.onepoint が {length}字（目安 {low}〜{high}字）")
    for i, item in enumerate(copy.get("achievements") or []):
        if not item.get("text"):
            rep.error(f"copy.achievements[{i}] に text がない")
        if item.get("source") not in source_keys:
            rep.error(f"copy.achievements[{i}] の出典が sources にない")
        picture = item.get("image")
        if picture:
            for field in ("file", "credit", "license", "source_url", "alt"):
                if not picture.get(field):
                    rep.error(f"copy.achievements[{i}].image に {field} がない")
            if picture.get("license") == "要確認":
                rep.error(f"copy.achievements[{i}].image のライセンスが未確認のまま")


def check_lineage(data: dict, source_keys: set, known_ids: set, rep: Report):
    for i, edge in enumerate((data.get("lineage") or {}).get("inherits") or []):
        where = f"lineage.inherits[{i}]"
        target = edge.get("from")
        if not target or not ID_PATTERN.match(str(target)):
            rep.error(f"{where} の from が不正: {target}")
        elif target == data.get("id"):
            rep.error(f"{where} が自分自身を指している")
        elif target not in known_ids:
            rep.warn(f"{where} の {target} はまだ図鑑にない（追加候補）")
        if edge.get("relation") not in RELATIONS:
            rep.error(f"{where} の relation が不正: {edge.get('relation')}")
        if "confirmed" not in edge:
            rep.error(f"{where} に confirmed がない")
        if edge.get("source") and edge["source"] not in source_keys:
            rep.error(f"{where} の出典が sources にない")
        if edge.get("confirmed") and not edge.get("source"):
            rep.warn(f"{where} は確定済みだが出典がない")

    # まだ図鑑にない後継（lineage.passes_to）。相手が図鑑に入ったら、相手の inherits に移す。
    for i, edge in enumerate((data.get("lineage") or {}).get("passes_to") or []):
        where = f"lineage.passes_to[{i}]"
        target = edge.get("to")
        if not target or not ID_PATTERN.match(str(target)):
            rep.error(f"{where} の to が不正: {target}")
        elif target == data.get("id"):
            rep.error(f"{where} が自分自身を指している")
        elif target in known_ids:
            rep.warn(f"{where} の {target} は図鑑に登録済み。相手の inherits に移して、ここから消す")
        if not edge.get("name"):
            rep.error(f"{where} に name（表示名）がない")
        if edge.get("relation") not in RELATIONS - {"sibling", "carried"}:
            rep.error(f"{where} の relation が不正: {edge.get('relation')}")
        if "confirmed" not in edge:
            rep.error(f"{where} に confirmed がない")
        if not edge.get("source"):
            rep.error(f"{where} に出典がない")
        elif edge["source"] not in source_keys:
            rep.error(f"{where} の出典が sources にない")


def check_science(data: dict, source_keys: set, known_ids: set, rep: Report):
    """探査のバトン（science.follows）と、まだ解かれていない謎（science.open）。
    どちらも公式ページの記述が根拠なので、出典を必須にする。"""
    science = data.get("science") or {}
    destinations = ((data.get("facts") or {}).get("destination") or {}).get("value") or []

    def check_common(item: dict, where: str):
        if "confirmed" not in item:
            rep.error(f"{where} に confirmed がない")
        if not item.get("source"):
            rep.error(f"{where} に出典がない")
        elif item["source"] not in source_keys:
            rep.error(f"{where} の出典が sources にない")
        if item.get("destination") and item["destination"] not in destinations:
            rep.error(f"{where} の destination がこの機体の目的地にない: {item['destination']}")

    for i, link in enumerate(science.get("follows") or []):
        where = f"science.follows[{i}]"
        target = link.get("from")
        if not target or not ID_PATTERN.match(str(target)):
            rep.error(f"{where} の from が不正: {target}")
        elif target == data.get("id"):
            rep.error(f"{where} が自分自身を指している")
        elif target not in known_ids:
            if not link.get("name"):
                rep.error(f"{where} の {target} は図鑑にないので name（表示名）が必要")
            rep.warn(f"{where} の {target} はまだ図鑑にない（追加候補）")
        for field in ("question", "answer"):
            if not link.get(field):
                rep.error(f"{where} に {field} がない")
        if link.get("known"):
            if not link.get("known_source"):
                rep.error(f"{where} に known があるのに known_source（前の機体の成果の出典）がない")
            elif link["known_source"] not in source_keys:
                rep.error(f"{where} の known_source が sources にない")
        elif link.get("known_source"):
            rep.error(f"{where} に known_source があるのに known がない")
        check_common(link, where)

    for i, item in enumerate(science.get("open") or []):
        where = f"science.open[{i}]"
        if not item.get("question"):
            rep.error(f"{where} に question がない")
        check_common(item, where)


def check_links(data: dict, rep: Report):
    links = data.get("links") or {}
    excluded = set(data.get("excluded_links") or [])
    for kind in ("note", "articles", "books", "movies"):
        for i, link in enumerate(links.get(kind) or []):
            where = f"links.{kind}[{i}]"
            url = link.get("url", "")
            if not link.get("title") or not str(url).startswith("http"):
                rep.error(f"{where} は title と url（http〜）が必要")
            if url in excluded:
                rep.error(f"{where} は excluded_links で外したリンク")
            if kind in {"books", "movies"} and not link.get("verified"):
                rep.error(f"{where} に verified（実在を確認した日）がない")


def check_review_ready(data: dict, rep: Report):
    """公開する（reviewed）機体だけに課す条件。"""
    if data.get("status") != "reviewed":
        return
    if not isinstance(data.get("zukan_no"), int):
        rep.error("reviewed なのに zukan_no がない")
    main = (data.get("image") or {}).get("main")
    if main:
        for field in ("file", "credit", "license", "source_url", "alt"):
            if not main.get(field):
                rep.error(f"image.main に {field} がない")
        if main.get("license") == "要確認":
            rep.error("image.main のライセンスが未確認のまま")


def check_file(path: Path, known_ids: set) -> Report:
    rep = Report()
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as err:
        rep.error(f"YAML として読めない: {err}")
        return rep
    if not isinstance(data, dict):
        rep.error("中身が辞書ではない")
        return rep

    if data.get("id") != path.stem:
        rep.error(f"id（{data.get('id')}）がファイル名と一致しない")
    if not ID_PATTERN.match(str(data.get("id", ""))):
        rep.error("id は英小文字・数字・ハイフンのみ")
    if data.get("status") not in STATUSES:
        rep.error(f"status が不正: {data.get('status')}")
    if data.get("state") not in STATES:
        rep.error(f"state が不正: {data.get('state')}")
    name = data.get("name") or {}
    if not name.get("ja") or not name.get("en"):
        rep.error("name.ja と name.en が必要")
    if not data.get("agencies"):
        rep.error("agencies が空")
    types = data.get("type") or []
    if not types:
        rep.error("type が空")
    for value in types:
        if value not in TYPES:
            rep.error(f"type が不正: {value}")

    source_keys = check_sources(data, rep)
    check_facts(data, source_keys, rep)
    check_events(data, source_keys, rep)
    check_copy(data, source_keys, rep)
    check_lineage(data, source_keys, known_ids, rep)
    check_science(data, source_keys, known_ids, rep)
    check_links(data, rep)
    check_review_ready(data, rep)

    for dotted in data.get("locked") or []:
        try:
            get_path(data, dotted)
        except (KeyError, TypeError):
            rep.error(f"locked のパスが存在しない: {dotted}")
    return rep


def resolve(arg: str) -> Path:
    path = Path(arg)
    return path if path.suffix == ".yaml" else DATA_DIR / f"{arg}.yaml"


def check_zukan_numbers(paths: list[Path]) -> list[str]:
    seen: dict[int, str] = {}
    errors = []
    for path in paths:
        try:
            number = (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("zukan_no")
        except yaml.YAMLError:
            continue
        if number is None:
            continue
        if number in seen:
            errors.append(f"zukan_no {number} が重複: {seen[number]} と {path.stem}")
        seen[number] = path.stem
    return errors


def main() -> int:
    all_paths = sorted(DATA_DIR.glob("*.yaml"))
    known_ids = {p.stem for p in all_paths}
    targets = [resolve(a) for a in sys.argv[1:]] or all_paths
    if not targets:
        print("検査対象がありません")
        return 0

    total_errors = 0
    for path in targets:
        if not path.exists():
            print(f"NG  {path}: ファイルがない")
            total_errors += 1
            continue
        rep = check_file(path, known_ids)
        mark = "NG" if rep.errors else "OK"
        print(f"{mark}  {path.stem}（エラー {len(rep.errors)}、警告 {len(rep.warnings)}）")
        for message in rep.errors:
            print(f"    エラー: {message}")
        for message in rep.warnings:
            print(f"    警告: {message}")
        total_errors += len(rep.errors)

    for message in check_zukan_numbers(all_paths):
        print(f"NG  {message}")
        total_errors += 1
    return 1 if total_errors else 0


if __name__ == "__main__":
    sys.exit(main())
