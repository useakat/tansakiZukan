#!/usr/bin/env python3
"""探査機と惑星の位置を NASA JPL Horizons から取得し、軌道図用の JSON を作る。

使い方:
    python3 scripts/fetch_trajectory.py <機体ID>
    python3 scripts/fetch_trajectory.py <機体ID> --around-only   # 第2幕（around）だけ取り直す
    python3 scripts/fetch_trajectory.py <機体ID> --cruise-only   # 立体の図にする第1幕（cruise）だけ取り直す（approach があれば、それも）
    python3 scripts/fetch_trajectory.py <機体ID> --approach-only # 到着の場面に出す衛星（cruise.approach）だけ取り直す
    python3 scripts/fetch_trajectory.py <機体ID> --moons-only    # フライバイの場面に出す衛星（cruise.moons）だけ取り直す
    python3 scripts/fetch_trajectory.py <機体ID> --tail-only     # 第2幕の終わりの細かい位置（around.end_fine）だけ足し直す

機体の yaml の `trajectory` を読む:
    trajectory:
      horizons_id: "-82"            # Horizons での探査機の番号
      start: 1997-10-16             # 図を始める日（Horizons にデータがある日から）
      end: 2004-07-01               # 図を終える日
      step_days: 4                  # 位置を取る間隔（日）
      bodies:                       # 一緒に描く天体
        - venus                     # 惑星は名前だけ
        - { id: eros, horizons: "433;" }                           # 小惑星・彗星は、Horizons での指定を書く
        - { id: comet, horizons: "DES=19P;CAP", name: ボレリー彗星 }  # name は図に出す名前（省くと id の表示名）
      source: s9

目的地に着いたあとの周回も描くときは、`trajectory.around` を足す（第2幕。中心の天体のまわりの図）:
      around:
        title: 土星を回った13年     # 図の題
        center: saturn              # 中心にする惑星
        start: 2004-07-01
        end: 2017-09-15
        end_time: "10:00"           # 終わりの日の時刻（世界時）。省くと 00:00。Horizons にデータがある時刻まで
        step_minutes: 10            # 位置を取る間隔（分）。取ったあと、曲がりの小さい所の点は間引く
        bodies:                     # 一緒に描く衛星
          - { id: titan, horizons: "606", name: タイタン }
          - { id: enceladus, horizons: "602", name: エンケラドス }   # ring_only: true を付けると、軌道の輪だけ描く
        probes:                     # 途中で切り離した子機（着陸機など）。切り離しから終わりまでの位置を取る
          - { id: huygens, horizons: "-150", name: ホイヘンス, start: 2004-12-25, start_time: "02:10", end: 2005-01-14, end_time: "12:00" }
                                    # note を付けると、図の注記に出る（データの性質など）
                                    # start_time / end_time は世界時で、step_minutes の倍数の時刻。Horizons にデータがある範囲で
        rings: [74658, 136780]      # 環の内側と外側の半径（km）。出典は rings_source
        rings_source: s10
        source: s9
    出力は site/src/trajectories/<機体ID>-around.json。座標は中心の天体の赤道面の x, y（1000km 単位）。
    衛星のそばを通る前後（3万km 以内と、around.flybys の一覧にある回。その前後1時間）は、探査機と衛星の位置を step_minutes おきにそのまま持つ
    （bodies[].fine。面からの高さ z も入る）。最接近の距離を正しく出すため。
    sun は、中心の天体から見た太陽の向き（長さ1のベクトル、30日おき）。図に太陽の方角を描くため。

目的地までの旅（第1幕）も立体の図にするときは、`trajectory.cruise` を足す（太陽を中心にした、第2幕と同じ形のデータ）:
      cruise:
        step_minutes: 10            # 位置を取る間隔（分）。期間は trajectory.start〜end
        bodies: [venus, earth, mars, jupiter, saturn]   # 一緒に描く惑星
        flybys:                     # フライバイの一覧（body・name・date。time があれば世界時）
          - { body: venus, name: 1回目, date: 1998-04-26 }
    出力は site/src/trajectories/<機体ID>-cruise.json。座標は太陽を中心とした黄道面の x, y と、面からの高さ z（1000km 単位）。
    100万km より遠くを通るフライバイは、いちばん近づく時刻の前後1時間だけ細かい位置を持つ。
    到着の場面に、目的地の衛星を出すときは、cruise に approach を足す（around が必要。中心と衛星は around と同じ）:
        approach: { days: 30 }      # 着く日（trajectory.end）の何日前から取るか。終わりは cruise.end_time
    出力は site/src/trajectories/<機体ID>-approach.json（around と同じ形。目的地を中心にした、着く前の衛星の位置）。
    フライバイの場面に、その惑星の衛星を出すときは、cruise に moons を足す:
        moons:
          - { center: earth, date: 1999-08-18, days: 20, bodies: [ { id: moon, horizons: "301", name: 月 } ] }
                                    # center：惑星。date の前後 days 日ぶんの、衛星の位置を取る
    出力は site/src/trajectories/<機体ID>-moons.json。座標は、惑星を中心とした黄道面の x, y と、面からの高さ z（1000km 単位）。

出力: site/src/trajectories/<機体ID>.json
- 座標は太陽を中心とした黄道面の x, y（天文単位）。上（北）から見下ろした図になる。
- planets[].orbit は、その天体が太陽を1周する間の位置（軌道の輪を描くため）。
  小惑星・彗星の1周の日数は、Horizons の軌道要素（PR）から取る。
- 取得した値は加工しない（小数4桁に丸めるだけ）。
"""
import json
import subprocess
import sys
import time
from datetime import date, timedelta
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
API = "https://ssd.jpl.nasa.gov/api/horizons.api"
# 惑星の Horizons 番号と、太陽を1周する日数（軌道の輪を取る期間に使う）
BODIES = {
    "mercury": ("199", 88.0), "venus": ("299", 224.7), "earth": ("399", 365.26), "mars": ("499", 687.0),
    "jupiter": ("599", 4332.6), "saturn": ("699", 10759.2), "uranus": ("799", 30688.5), "neptune": ("899", 60182.0),
}
ORBIT_POINTS = 120
INTERVAL_SEC = 1


LAST_TEXT = ""  # 直前の応答の全文（中心の天体の半径を読むのに使う）


def query(command: str, kind: str, start: str, stop: str, step: str,
          center: str = "500@10", plane: str = "ECLIPTIC", units: str = "AU-D") -> list[list[str]]:
    """Horizons に問い合わせ、$$SOE〜$$EOE の行をカンマで分けて返す。kind は VECTORS か ELEMENTS。"""
    global LAST_TEXT
    params = {
        "format": "text", "COMMAND": f"'{command}'", "EPHEM_TYPE": f"'{kind}'", "CENTER": f"'{center}'",
        "REF_PLANE": f"'{plane.split()[0]}'", "START_TIME": f"'{start}'", "STOP_TIME": f"'{stop}'", "STEP_SIZE": f"'{step}'",
        "VEC_TABLE": "'1'", "OUT_UNITS": f"'{units}'", "CSV_FORMAT": "'YES'",
    }
    # REF_PLANE：BODY EQUATOR は BODY と書く（Horizons が、空白の入った値を受け付けなくなったため）
    args = ["curl", "--silent", "--max-time", "300", "--get", API]
    for key, value in params.items():
        args += ["--data-urlencode", f"{key}={value}"]
    # 応答が空のことがある（続けて問い合わせたとき）。間をあけて、4回まで取り直す
    for attempt in range(6):
        text = subprocess.run(args, capture_output=True, check=False).stdout.decode("utf-8", "replace")
        if text.strip():
            break
        time.sleep(20 * (attempt + 1))
    LAST_TEXT = text
    if "$$SOE" not in text:
        tail = " / ".join(line.strip() for line in text.strip().splitlines()[-4:])
        sys.exit(f"Horizons から取得できない（{command}, {kind}, {start}〜{stop}）: {tail}")
    rows = text.split("$$SOE")[1].split("$$EOE")[0].strip().splitlines()
    time.sleep(INTERVAL_SEC)
    return [row.split(",") for row in rows]


def horizons(command: str, start: str, stop: str, step: str) -> list[tuple[float, float]]:
    """黄道面の (x, y) を天文単位で返す。"""
    return [(round(float(c[2]), 4), round(float(c[3]), 4)) for c in query(command, "VECTORS", start, stop, step)]


def period_days(command: str, start: date) -> float:
    """小惑星・彗星が太陽を1周する日数（軌道要素の PR。列は EC, QR, IN, OM, W, Tp, N, MA, TA, A, AD, PR の順）。"""
    row = query(command, "ELEMENTS", start.isoformat(), (start + timedelta(days=1)).isoformat(), "1 d")[0]
    return float(row[13])


def around(craft_id: str, horizons_id: str, conf: dict, suffix: str = "around") -> None:
    """第2幕：中心の天体（惑星）のまわりを回る間の位置。中心の赤道面の x, y と、面からの高さ z を 1000km 単位で出す。
    center が sun のとき（第1幕を立体の図にするとき）は、太陽を中心とした黄道面の x, y と、面からの高さ z。"""
    import math
    import re

    start, end = conf["start"], conf["end"]
    solar = conf["center"] == "sun"
    if not solar and conf["center"] not in BODIES:
        sys.exit(f"around.center の {conf['center']} は惑星の名前でない")
    center_number = "10" if solar else BODIES[conf["center"]][0]
    center = f"500@{center_number}"
    plane = "ECLIPTIC" if solar else "BODY EQUATOR"
    minutes = int(conf.get("step_minutes", 10))
    stop_at = f"{end.isoformat()} {conf.get('end_time', '00:00')}"
    # 始まりの時刻（世界時）。打ち上げの日など、その日の途中からしかデータがないときに書く。通し番号 0 は、この時刻
    start_time = str(conf.get("start_time", "00:00"))
    sh, sm = map(int, start_time.split(":"))
    if (sh * 60 + sm) % minutes:
        sys.exit(f"start_time は step_minutes（{minutes}分）の倍数の時刻であること")
    first_steps = (sh * 60 + sm) // minutes  # その日の 0時から数えて、何個めか
    start_text = f"{start.isoformat()} {start_time}"
    kw = {"center": center, "plane": plane, "units": "KM-S"}

    def whole(command: str) -> list[tuple[float, float, float]]:
        """全期間の位置を step_minutes おきに取る。1年ずつに分けて取り（1回の行数に上限があるため）、つなぐ。"""
        out: list[tuple[float, float, float]] = []
        cursor = start
        while cursor < end:
            # 太陽を中心にした図は、3か月ずつ（1年分の応答は大きく、空で返ることが続いたため）
            nxt = min(cursor + timedelta(days=92) if solar else date(cursor.year + 1, cursor.month, cursor.day), end)
            stop = stop_at if nxt == end else nxt.isoformat()
            part = query(command, "VECTORS", start_text if cursor == start else cursor.isoformat(), stop, f"{minutes} m", **kw)
            if out:
                part = part[1:]  # 区切りの時刻は、前の回の最後と重なる
            out += [(float(c[2]) / 1000, float(c[3]) / 1000, float(c[4]) / 1000) for c in part]
            cursor = nxt
        return out

    # 探査機：通し番号（step_minutes おき）を付ける
    rows = whole(horizons_id)
    radius_text = re.search(r"Center radii\s*:\s*([0-9.]+)", LAST_TEXT)
    # 間引き：進む向きが6度変わるごと、または中心からの距離が15%変わるごとに1点残す
    # （曲がる所は細かく、まっすぐ進む所は粗く。遠くで折り返す所も角ばらない）
    kept = [0]
    turned = 0.0
    for i in range(1, len(rows) - 1):
        p_, c_, n_ = rows[i - 1], rows[i], rows[i + 1]
        a = [c_[k] - p_[k] for k in range(3)]
        b = [n_[k] - c_[k] for k in range(3)]
        cross = math.sqrt((a[1] * b[2] - a[2] * b[1]) ** 2 + (a[2] * b[0] - a[0] * b[2]) ** 2 + (a[0] * b[1] - a[1] * b[0]) ** 2)
        turned += abs(math.atan2(cross, a[0] * b[0] + a[1] * b[1] + a[2] * b[2]))  # 進む向きの変わり（立体で測る）
        ra, rb = math.hypot(*rows[kept[-1]]), math.hypot(*c_)
        if turned >= math.radians(6) or abs(rb - ra) >= 0.15 * max(ra, 1.0):
            kept.append(i)
            turned = 0.0
    kept.append(len(rows) - 1)
    if solar:
        # となり合う2点が両方残るのは、10分のあいだに向きが6度以上変わった所。惑星のそば（下で細かい位置に置きかえる）のほかは、
        # 位置のデータのつなぎ目の小さな段差（数百km）で、そのまま持つと、図で点と点をなめらかにつなぐときに道すじが大きくふくらむ。先の点を外す
        kept = [k for n, k in enumerate(kept) if n + 1 >= len(kept) or kept[n + 1] - k > 1]

    # 衛星のそばを通る前後（3万km 以内と、一覧 flybys にある回。その前後1時間）は、探査機も衛星も step_minutes おきの値をそのまま持つ（fine）。
    # 間引いた点や、粗い間隔の衛星の位置から補うと、最接近の距離が数千km ずれるため
    FINE_NEAR, FINE_PAD, FINE_FAR = 30.0, max(1, 60 // minutes), 1000.0
    fine_steps: set[int] = set()

    bodies = []
    for item in conf.get("bodies", []):
        if isinstance(item, str):  # 惑星は名前だけ（太陽を中心にした図）
            if item not in BODIES:
                sys.exit(f"bodies の {item} は惑星の名前でない")
            item = {"id": item, "horizons": BODIES[item][0]}
        number = str(item["horizons"])
        row = query(number, "ELEMENTS", start.isoformat(), (start + timedelta(days=1)).isoformat(), "1 d", center=center, plane=plane)[0]
        period = float(row[13])  # 1周の日数
        ring_minutes = max(1, round(period * 1440 / ORBIT_POINTS))
        ring_stop = start + timedelta(days=math.ceil(period) + 1)
        ring_step = f"{ring_minutes} m" if ring_minutes < 600 else f"{round(ring_minutes / 60)} h"  # 1周の長い天体は、時間のきざみで取る
        ring = query(number, "VECTORS", start.isoformat(), ring_stop.isoformat(), ring_step, **kw)[: ORBIT_POINTS + 1]
        entry = {"id": item["id"], "orbit": [[round(float(c[2]) / 1000, 1), round(float(c[3]) / 1000, 1)] for c in ring]}
        # 衛星の半径（Horizons の値。3つの軸の平均）。図で球として描く。
        # 半径は「中心にした天体」についてだけ返るので、衛星を中心にした問い合わせを1回する。
        # 基準面は黄道面（自転が不規則なハイペリオンには赤道面の定義がなく、BODY EQUATOR だと断られる。ここで読むのは半径だけ）
        query(center_number, "VECTORS", start.isoformat(), (start + timedelta(days=1)).isoformat(), "1 d", center=f"500@{number}", plane="ECLIPTIC", units="KM-S")
        radii_text = re.search(r"Center radii\s*:\s*([0-9.]+)\s*,\s*([0-9.]+)\s*,\s*([0-9.]+)", LAST_TEXT)
        if radii_text:
            entry["radius"] = round(sum(float(v) for v in radii_text.groups()) / 3 / 1000, 2)
        if item.get("name"):
            entry["name"] = item["name"]
        if not item.get("ring_only"):
            # 位置を取る間隔（時間）：1周の35%以下で、いちばん長いもの。図では円に沿って補う
            body_hours = next((h for h in (24, 12, 8, 6, 4, 3, 2, 1) if h <= period * 24 * 0.35), 1)
            path = query(number, "VECTORS", start_text, (end + timedelta(days=1)).isoformat(), f"{body_hours} h", **kw)
            # 太陽を中心にした図では、面からの高さ z も持つ（惑星の軌道は黄道面から数度傾いていて、遠い惑星では高さが何千万km にもなる）
            entry["path"] = [[round(float(c[n]) / 1000, 1) for n in ((2, 3, 4) if solar else (2, 3))] for c in path]
            entry["every"] = body_hours * 60 // minutes  # 探査機の通し番号で、何個おきか
            full = whole(number)
            if len(full) != len(rows):
                sys.exit(f"{item['id']} の点の数が探査機と合わない（{len(full)} / {len(rows)}）")
            near: set[int] = set()
            pad = lambda lo, hi: near.update(range(max(0, lo - FINE_PAD), min(len(rows) - 1, hi + FINE_PAD) + 1))
            dist = [math.dist(c, m) for c, m in zip(rows, full)]
            for i, d in enumerate(dist):
                if d < FINE_NEAR:
                    pad(i, i)
            # 一覧（flybys）にあるフライバイは、3万km より遠くを通る回も細かい位置を持つ：
            # いちばん近づく時刻から、距離がその2倍になるまでの前後
            for flyby in conf.get("flybys", []):
                if flyby.get("body") != item["id"]:
                    continue
                at = (flyby["date"] - start).days * 1440 / minutes - first_steps
                if flyby.get("time"):
                    h, m, sec = (list(map(int, str(flyby["time"]).split(":"))) + [0])[:3]
                    at += (h * 60 + m + sec / 60) / minutes
                    lo, hi = round(at) - 6, round(at) + 6
                else:  # 時刻がなければ、その日のうちで探す
                    lo, hi = round(at), round(at + 1440 / minutes)
                lo, hi = max(0, lo), min(len(rows) - 1, hi)
                if lo > hi:
                    continue
                k = min(range(lo, hi + 1), key=dist.__getitem__)
                if dist[k] < FINE_NEAR:
                    continue
                lo = hi = k
                # 100万km より遠くを通る回（惑星の遠いフライバイ）は、いちばん近づく時刻の前後だけ（距離が2倍になるまでだと、何十日分にもなる）
                while dist[k] < FINE_FAR and lo > 0 and dist[lo] < 2 * dist[k]:
                    lo -= 1
                while dist[k] < FINE_FAR and hi < len(rows) - 1 and dist[hi] < 2 * dist[k]:
                    hi += 1
                pad(lo, hi)
            spans: list[list[int]] = []
            for i in sorted(near):
                if spans and i <= spans[-1][1] + 1:
                    spans[-1][1] = i
                else:
                    spans.append([i, i])
            entry["fine"] = [{"from": lo, "path": [[round(v, 3) for v in full[i]] for i in range(lo, hi + 1)]} for lo, hi in spans]
            for lo, hi in spans:
                fine_steps.update(range(lo, hi + 1))
        bodies.append(entry)
    if solar and first_steps:
        # 始まりの時刻を書いた図（打ち上げの直後から始める図）：はじめの2日は、間引かない
        # （出発した天体のそばの道すじは、太陽から見るとほとんど曲がらないので、間引くと数日おきの点になる）
        fine_steps.update(range(0, min(len(rows), 2 * 1440 // minutes)))
    # 探査機の点：間引いた点（100km 単位）と、衛星のそばの点（間引かず、1km 単位）
    craft = [[i, *(round(v, 3 if i in fine_steps else 1) for v in rows[i])] for i in sorted(set(kept) | fine_steps)]
    if solar and minutes > 1:
        # 太陽を中心にした図：惑星のそばは、1分おきで取り直す（惑星のすぐそばでは10分で数千km 進み、道すじが大きく曲がるので、
        # 10分おきの位置から補うと最接近の高度が数十km ずれる）。細かい位置の時刻は、通し番号の小数（1分 = 1/minutes）で持つ
        from datetime import datetime
        day0 = datetime.fromisoformat(start.isoformat()) + timedelta(minutes=first_steps * minutes)
        stamp = lambda i: (day0 + timedelta(minutes=i * minutes)).strftime("%Y-%m-%d %H:%M")
        minute_rows: dict[float, list[float]] = {}
        covered: set[int] = set()
        for entry in bodies:
            number = str(next(BODIES[b][0] if isinstance(b, str) else b["horizons"] for b in conf["bodies"] if (b if isinstance(b, str) else b["id"]) == entry["id"]))
            for span in entry.get("fine", []):
                lo, hi = span["from"], span["from"] + len(span["path"]) - 1
                body_part = query(number, "VECTORS", stamp(lo), stamp(hi), "1 m", **kw)
                craft_part = query(horizons_id, "VECTORS", stamp(lo), stamp(hi), "1 m", **kw)
                if len(body_part) != (hi - lo) * minutes + 1 or len(craft_part) != len(body_part):
                    sys.exit(f"{entry['id']} の細かい位置の点の数が合わない（{len(body_part)} / {len(craft_part)} / {(hi - lo) * minutes + 1}）")
                span["step"] = round(1 / minutes, 6)
                span["path"] = [[round(float(c[n]) / 1000, 3) for n in (2, 3, 4)] for c in body_part]
                for k, c in enumerate(craft_part):
                    minute_rows[round(lo + k / minutes, 4)] = [round(float(c[n]) / 1000, 3) for n in (2, 3, 4)]
                covered.update(range(lo, hi + 1))
        craft = sorted([row for row in craft if row[0] not in covered] + [[t, *v] for t, v in minute_rows.items()])

    # 途中で切り離した子機：切り離しから終わりまでの位置を、探査機と同じ間隔で取る（間引かない）。
    # from は、探査機の通し番号で数えた最初の時刻
    probes = []
    for item in conf.get("probes", []):
        from datetime import datetime
        clock = lambda day, hm: datetime.fromisoformat(f"{day.isoformat()} {hm}")
        first, final = clock(item["start"], item.get("start_time", "00:00")), clock(item["end"], item.get("end_time", "00:00"))
        offset = (first - clock(start, start_time)).total_seconds() / 60 / minutes
        if offset != int(offset) or final <= first:
            sys.exit(f"probes の {item['id']}：start_time は step_minutes（{minutes}分）の倍数の時刻で、end が後であること")
        part = query(str(item["horizons"]), "VECTORS", first.strftime("%Y-%m-%d %H:%M"), final.strftime("%Y-%m-%d %H:%M"), f"{minutes} m", **kw)
        entry = {"id": item["id"], "from": int(offset), "path": [[round(float(c[n]) / 1000, 3) for n in (2, 3, 4)] for c in part]}  # 1km 単位（衛星に着く所で、衛星の細かい位置と重なるように）
        if item.get("name"):
            entry["name"] = item["name"]
        probes.append(entry)
    out = {
        "id": craft_id, "center": conf["center"], "start": f"{start.isoformat()}T{start_time}:00Z" if first_steps else start.isoformat(), "end": end.isoformat(), "step_minutes": minutes,
        "unit": "1000km", "source": "NASA/JPL Horizons", "craft": craft, "bodies": bodies,
    }
    if not solar:
        # 太陽の方角：中心の天体から見た太陽の向き（長さ1）を、30日おきに取る。sun.au は期間のはじめの距離（天文単位）
        SUN_DAYS = 30
        sun_rows = query("10", "VECTORS", start_text, stop_at, f"{SUN_DAYS} d", **kw)
        sun_path = []
        for c in sun_rows:
            v = (float(c[2]), float(c[3]), float(c[4]))
            sun_path.append([round(x / math.hypot(*v), 4) for x in v])
        first_sun = math.hypot(*(float(sun_rows[0][n]) for n in (2, 3, 4)))
        out["sun"] = {"step_days": SUN_DAYS, "au": round(first_sun / 149597870.7, 2), "path": sun_path}
    if radius_text:
        out["center_radius"] = round(float(radius_text.group(1)) / 1000, 1)
    if probes:
        out["probes"] = probes
    if conf.get("rings"):
        out["rings"] = [round(float(value) / 1000, 1) for value in conf["rings"]]
    path = ROOT / "site" / "src" / "trajectories" / f"{craft_id}-{suffix}.json"
    path.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
    print(f"OK  {path.relative_to(ROOT)}（取得 {len(rows)}点 → 間引いて {len(craft)}点、衛星 {len(bodies)}個、{path.stat().st_size // 1024}KB）")


def tail(craft_id: str, horizons_id: str, conf: dict) -> None:
    """第2幕の終わりを細かく足す：around.end_time から around.end_fine.time までの探査機の位置を、end_fine.step_minutes おき（省くと1分）に取り、
    いまある <id>-around.json の終わりに足す（時刻は、通し番号の小数）。天体へ突入して終わる図で、突入の直前まで見せるため。
    時刻は Horizons の時刻系（TDB）で、ほかの位置と同じ。"""
    import math
    from datetime import datetime
    setup = conf["end_fine"]
    minutes, fine = int(conf.get("step_minutes", 10)), int(setup.get("step_minutes", 1))
    path = ROOT / "site" / "src" / "trajectories" / f"{craft_id}-around.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    day0 = datetime.fromisoformat(f"{conf['start'].isoformat()} {conf.get('start_time', '00:00')}")
    first = datetime.fromisoformat(f"{conf['end'].isoformat()} {conf.get('end_time', '00:00')}")
    final = datetime.fromisoformat(f"{conf['end'].isoformat()} {setup['time']}")
    base = (first - day0).total_seconds() / 60 / minutes
    if final <= first or base != int(base):
        sys.exit("end_fine.time は around.end_time より後の時刻であること")
    craft = [row for row in data["craft"] if row[0] <= base]  # 前に足した分は、いちど外す
    if craft[-1][0] != int(base):
        sys.exit(f"{path.name} の終わり（{craft[-1][0]}）が around.end_time（{int(base)}）と合わない")
    kw = {"center": f"500@{BODIES[conf['center']][0]}", "plane": "BODY EQUATOR", "units": "KM-S"}
    part = query(horizons_id, "VECTORS", first.strftime("%Y-%m-%d %H:%M"), final.strftime("%Y-%m-%d %H:%M"), f"{fine} m", **kw)
    rows = [[round(float(c[n]) / 1000, 3) for n in (2, 3, 4)] for c in part]
    gap = max(abs(a - b) for a, b in zip(rows[0], craft[-1][1:4]))
    if gap > 0.11:
        sys.exit(f"細かい位置のはじめが、いまの終わりの位置と合わない（差 {gap * 1000:.0f}km）")
    craft[-1] = [craft[-1][0], *rows[0]]
    craft += [[round(base + k * fine / minutes, 4), *row] for k, row in enumerate(rows) if k]
    data["craft"] = craft
    path.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    r = math.hypot(*rows[-1])
    print(f"OK  {path.relative_to(ROOT)}（終わりに {len(rows) - 1}点を足した。最後は中心から {r * 1000:.0f}km、{path.stat().st_size // 1024}KB）")


def moons(craft_id: str, groups: list) -> None:
    """フライバイの場面に出す、惑星の衛星：惑星を中心とした黄道面の x, y, z（1000km 単位）を、フライバイの日の前後 days 日ぶん取る。"""
    import math
    import re

    out_groups = []
    for group in groups:
        if group.get("center") not in BODIES:
            sys.exit(f"cruise.moons の center {group.get('center')} は惑星の名前でない")
        days = int(group.get("days", 20))
        if not isinstance(group.get("date"), date) or days < 1:
            sys.exit("cruise.moons は date（YYYY-MM-DD）と、1 以上の days が要る")
        planet = BODIES[group["center"]][0]
        first, final = group["date"] - timedelta(days=days), group["date"] + timedelta(days=days)
        kw = {"center": f"500@{planet}", "plane": "ECLIPTIC", "units": "KM-S"}
        km = lambda rows: [[round(float(c[n]) / 1000, 1) for n in (2, 3, 4)] for c in rows]
        bodies = []
        for item in group.get("bodies", []):
            number = str(item["horizons"])
            row = query(number, "ELEMENTS", first.isoformat(), (first + timedelta(days=1)).isoformat(), "1 d", center=f"500@{planet}", plane="ECLIPTIC")[0]
            period = float(row[13])  # 1周の日数
            ring_minutes = max(1, round(period * 1440 / ORBIT_POINTS))
            ring = query(number, "VECTORS", first.isoformat(), (first + timedelta(days=math.ceil(period) + 1)).isoformat(), f"{ring_minutes} m", **kw)[: ORBIT_POINTS + 1]
            # 位置を取る間隔（時間）：1周の 1/16 以下で、いちばん長いもの。図では、円に沿って補う
            hours = next((h for h in (24, 12, 8, 6, 4, 3, 2, 1) if h <= period * 24 / 16), 1)
            path = query(number, "VECTORS", first.isoformat(), final.isoformat(), f"{hours} h", **kw)
            entry = {"id": item["id"], "step_hours": hours, "orbit": km(ring), "path": km(path)}
            # 衛星の半径（Horizons の値。3つの軸の平均）：衛星を中心にした問い合わせを1回して読む
            query(planet, "VECTORS", first.isoformat(), (first + timedelta(days=1)).isoformat(), "1 d", center=f"500@{number}", plane="ECLIPTIC", units="KM-S")
            radii = re.search(r"Center radii\s*:\s*([0-9.]+)\s*,\s*([0-9.]+)\s*,\s*([0-9.]+)", LAST_TEXT)
            if radii:
                entry["radius"] = round(sum(float(v) for v in radii.groups()) / 3 / 1000, 2)
            if item.get("name"):
                entry["name"] = item["name"]
            bodies.append(entry)
        out_groups.append({"center": group["center"], "start": first.isoformat(), "end": final.isoformat(), "bodies": bodies})
    out = {"id": craft_id, "unit": "1000km", "source": "NASA/JPL Horizons", "groups": out_groups}
    path = ROOT / "site" / "src" / "trajectories" / f"{craft_id}-moons.json"
    path.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
    print(f"OK  {path.relative_to(ROOT)}（{len(out_groups)}回のフライバイ、衛星 {sum(len(g['bodies']) for g in out_groups)}個、{path.stat().st_size // 1024}KB）")


def main() -> int:
    if len(sys.argv) not in (2, 3) or (len(sys.argv) == 3 and sys.argv[2] not in ("--around-only", "--cruise-only", "--approach-only", "--moons-only", "--tail-only")):
        print(__doc__)
        return 2
    craft_id = sys.argv[1]
    data = yaml.safe_load((ROOT / "database" / "spacecraft" / f"{craft_id}.yaml").read_text(encoding="utf-8"))
    conf = data.get("trajectory")
    if not conf:
        sys.exit(f"{craft_id}.yaml に trajectory がない")
    def cruise() -> None:
        # 第1幕を立体の図にするデータ：太陽を中心に、trajectory.start〜end を第2幕と同じ形で取る
        # （cruise.start と cruise.start_time があれば、その日時から。打ち上げの直後から始めるとき）
        around(craft_id, str(conf["horizons_id"]), {**conf["cruise"], "center": "sun", "start": conf["cruise"].get("start", conf["start"]), "end": conf["end"]}, suffix="cruise")

    def approach() -> None:
        # 到着の場面に出す衛星：目的地を中心に、着く日の days 日前から cruise.end_time までを、第2幕と同じ形で取る
        # （衛星は第2幕と同じ。軌道の輪だけの衛星は入れない。フライバイや子機は、ここでは扱わない）
        setup, base = conf["cruise"]["approach"], conf.get("around")
        if not base:
            sys.exit(f"{craft_id}.yaml に trajectory.around がない（cruise.approach は、around の中心と衛星を使う）")
        days = int(setup.get("days", 30))
        if days < 1:
            sys.exit("cruise.approach.days は 1 以上")
        bodies = [{k: v for k, v in item.items() if k in ("id", "horizons", "name")} for item in base.get("bodies", []) if not item.get("ring_only")]
        part = {"center": base["center"], "start": conf["end"] - timedelta(days=days), "end": conf["end"],
                "end_time": conf["cruise"].get("end_time", "00:00"), "step_minutes": int(conf["cruise"].get("step_minutes", 10)), "bodies": bodies}
        around(craft_id, str(conf["horizons_id"]), part, suffix="approach")

    if len(sys.argv) == 3 and sys.argv[2] == "--moons-only":
        if not (conf.get("cruise") or {}).get("moons"):
            sys.exit(f"{craft_id}.yaml に trajectory.cruise.moons がない")
        moons(craft_id, conf["cruise"]["moons"])
        return 0
    if len(sys.argv) == 3 and sys.argv[2] == "--tail-only":
        if not (conf.get("around") or {}).get("end_fine"):
            sys.exit(f"{craft_id}.yaml に trajectory.around.end_fine がない")
        tail(craft_id, str(conf["horizons_id"]), conf["around"])
        return 0
    if len(sys.argv) == 3 and sys.argv[2] == "--approach-only":
        if not (conf.get("cruise") or {}).get("approach"):
            sys.exit(f"{craft_id}.yaml に trajectory.cruise.approach がない")
        approach()
        return 0
    if len(sys.argv) == 3 and sys.argv[2] == "--cruise-only":
        if not conf.get("cruise"):
            sys.exit(f"{craft_id}.yaml に trajectory.cruise がない")
        cruise()
        if conf["cruise"].get("approach"):
            approach()
        if conf["cruise"].get("moons"):
            moons(craft_id, conf["cruise"]["moons"])
        return 0
    if len(sys.argv) == 3:  # --around-only：第2幕だけ取り直す
        if not conf.get("around"):
            sys.exit(f"{craft_id}.yaml に trajectory.around がない")
        around(craft_id, str(conf["horizons_id"]), conf["around"])
        if conf["around"].get("end_fine"):
            tail(craft_id, str(conf["horizons_id"]), conf["around"])
        return 0
    start, end, step = conf["start"], conf["end"], int(conf.get("step_days", 4))
    if not isinstance(start, date) or not isinstance(end, date) or end <= start:
        sys.exit("trajectory.start / end は日付（YYYY-MM-DD）で、end が後であること")
    craft = horizons(str(conf["horizons_id"]), start.isoformat(), end.isoformat(), f"{step} d")
    planets = []
    for item in conf.get("bodies", []):
        if isinstance(item, dict):  # 小惑星・彗星
            body, number = item["id"], str(item["horizons"])
            period = period_days(number, start)
        elif item in BODIES:
            body = item
            number, period = BODIES[body]
        else:
            sys.exit(f"bodies の {item} は惑星の名前でない。小惑星・彗星は {{ id: ..., horizons: ... }} の形で書く（惑星: {', '.join(BODIES)}）")
        path = horizons(number, start.isoformat(), end.isoformat(), f"{step} d")
        if len(path) != len(craft):
            sys.exit(f"{body} の点の数が探査機と合わない（{len(path)} / {len(craft)}）")
        ring_end = start + timedelta(days=round(period))
        ring = horizons(number, start.isoformat(), ring_end.isoformat(), str(ORBIT_POINTS))
        entry = {"id": body, "path": path, "orbit": ring}
        if isinstance(item, dict):
            entry["small"] = True
            if item.get("name"):
                entry["name"] = item["name"]
        planets.append(entry)
    out = {
        "id": craft_id, "start": start.isoformat(), "end": end.isoformat(), "step_days": step,
        "source": "NASA/JPL Horizons", "craft": craft, "planets": planets,
    }
    path = ROOT / "site" / "src" / "trajectories" / f"{craft_id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
    print(f"OK  {path.relative_to(ROOT)}（探査機 {len(craft)}点、惑星 {len(planets)}個、{path.stat().st_size // 1024}KB）")
    if conf.get("cruise"):
        cruise()
        if conf["cruise"].get("approach"):
            approach()
        if conf["cruise"].get("moons"):
            moons(craft_id, conf["cruise"]["moons"])
    if conf.get("around"):
        around(craft_id, str(conf["horizons_id"]), conf["around"])
        if conf["around"].get("end_fine"):
            tail(craft_id, str(conf["horizons_id"]), conf["around"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
