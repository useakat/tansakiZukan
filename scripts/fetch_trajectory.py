#!/usr/bin/env python3
"""探査機と惑星の位置を NASA JPL Horizons から取得し、軌道図用の JSON を作る。

使い方:
    python3 scripts/fetch_trajectory.py <機体ID>

機体の yaml の `trajectory` を読む:
    trajectory:
      horizons_id: "-82"            # Horizons での探査機の番号
      start: 1997-10-16             # 図を始める日（Horizons にデータがある日から）
      end: 2004-07-01               # 図を終える日
      step_days: 4                  # 位置を取る間隔（日）
      bodies: [venus, earth, jupiter, saturn]   # 一緒に描く惑星
      source: s9

出力: site/src/trajectories/<機体ID>.json
- 座標は太陽を中心とした黄道面の x, y（天文単位）。上（北）から見下ろした図になる。
- planets[].orbit は、その惑星が太陽を1周する間の位置（軌道の輪を描くため）。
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


def horizons(command: str, start: str, stop: str, step: str) -> list[tuple[float, float]]:
    """黄道面の (x, y) を天文単位で返す。"""
    params = {
        "format": "text", "COMMAND": f"'{command}'", "EPHEM_TYPE": "'VECTORS'", "CENTER": "'500@10'",
        "REF_PLANE": "'ECLIPTIC'", "START_TIME": f"'{start}'", "STOP_TIME": f"'{stop}'", "STEP_SIZE": f"'{step}'",
        "VEC_TABLE": "'1'", "OUT_UNITS": "'AU-D'", "CSV_FORMAT": "'YES'",
    }
    args = ["curl", "--silent", "--max-time", "90", "--get", API]
    for key, value in params.items():
        args += ["--data-urlencode", f"{key}={value}"]
    text = subprocess.run(args, capture_output=True, check=False).stdout.decode("utf-8", "replace")
    if "$$SOE" not in text:
        tail = " / ".join(line.strip() for line in text.strip().splitlines()[-4:])
        sys.exit(f"Horizons から位置を取得できない（{command}, {start}〜{stop}）: {tail}")
    rows = text.split("$$SOE")[1].split("$$EOE")[0].strip().splitlines()
    time.sleep(INTERVAL_SEC)
    return [(round(float(c[2]), 4), round(float(c[3]), 4)) for c in (row.split(",") for row in rows)]


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    craft_id = sys.argv[1]
    data = yaml.safe_load((ROOT / "database" / "spacecraft" / f"{craft_id}.yaml").read_text(encoding="utf-8"))
    conf = data.get("trajectory")
    if not conf:
        sys.exit(f"{craft_id}.yaml に trajectory がない")
    start, end, step = conf["start"], conf["end"], int(conf.get("step_days", 4))
    if not isinstance(start, date) or not isinstance(end, date) or end <= start:
        sys.exit("trajectory.start / end は日付（YYYY-MM-DD）で、end が後であること")
    craft = horizons(str(conf["horizons_id"]), start.isoformat(), end.isoformat(), f"{step} d")
    planets = []
    for body in conf.get("bodies", []):
        if body not in BODIES:
            sys.exit(f"bodies の {body} は未対応（対応: {', '.join(BODIES)}）")
        number, period = BODIES[body]
        path = horizons(number, start.isoformat(), end.isoformat(), f"{step} d")
        if len(path) != len(craft):
            sys.exit(f"{body} の点の数が探査機と合わない（{len(path)} / {len(craft)}）")
        ring_end = start + timedelta(days=round(period))
        ring = horizons(number, start.isoformat(), ring_end.isoformat(), str(ORBIT_POINTS))
        planets.append({"id": body, "path": path, "orbit": ring})
    out = {
        "id": craft_id, "start": start.isoformat(), "end": end.isoformat(), "step_days": step,
        "source": "NASA/JPL Horizons", "craft": craft, "planets": planets,
    }
    path = ROOT / "site" / "src" / "trajectories" / f"{craft_id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
    print(f"OK  {path.relative_to(ROOT)}（探査機 {len(craft)}点、惑星 {len(planets)}個、{path.stat().st_size // 1024}KB）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
