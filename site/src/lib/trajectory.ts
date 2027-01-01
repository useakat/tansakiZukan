// 旅の軌跡の図に渡すデータを作る。
// 位置は scripts/fetch_trajectory.py が NASA/JPL Horizons から取得した site/src/trajectories/<id>.json。
import type { Spacecraft } from './data';
import { destinationLabel } from './labels';
import hyperionShape from '../shapes/hyperion.json';

const files = import.meta.glob('../trajectories/*.json', { eager: true, import: 'default' }) as Record<string, any>;
const DAY = 24 * 3600 * 1000;
const NAMES: Record<string, string> = { mercury: '水星', venus: '金星', earth: '地球', mars: '火星', jupiter: '木星', saturn: '土星', uranus: '天王星', neptune: '海王星' };
// 環の明るさと濃さ（内から外へ）。from / to は中心の天体の半径を1としたときの範囲
const RING_MAPS: Record<string, { file: string; from: number; to: number }> = { saturn: { file: 'images/bodies/saturn_rings.png', from: 1.2323, to: 2.3309 } };
const MOON_COLORS: Record<string, string> = { titan: '#e0a85a', enceladus: '#eef3ff', mimas: '#c8c8cc', tethys: '#e4e6ea', dione: '#d6d6d8', rhea: '#cdc9c2', iapetus: '#a8957c', hyperion: '#b9a48a', moon: '#cfcfd2', io: '#e6d27a', europa: '#d9cdb8', ganymede: '#b3a594', callisto: '#8f8576', pluto: '#cdb9a3' };
// 衛星の球に貼る地図（経度0度＝中心の天体を向く面が左右の端、北が上）。利用条件は docs/sources.md
const MOON_MAPS: Record<string, { file: string; credit: string; source: string }> = {
  // タイタンには貼らない：地表の地図（近赤外）はあるが、目に見える光ではもやに包まれていて地表は見えないため、もやの色の球で描く
  venus: { file: 'images/bodies/venus.jpg', credit: 'NASA Visualization Technology Applications and Development (VTAD)', source: 'https://science.nasa.gov/resource/venus-3d-model/' },
  earth: { file: 'images/bodies/earth.jpg', credit: 'NASA Visualization Technology Applications and Development (VTAD)', source: 'https://science.nasa.gov/resource/earth-with-clouds-3d-model/' },
  mars: { file: 'images/bodies/mars.jpg', credit: 'NASA/JPL-Caltech', source: 'https://science.nasa.gov/resource/planet-mars-3d-model/' },
  moon: { file: 'images/bodies/moon.jpg', credit: "NASA's Scientific Visualization Studio", source: 'https://svs.gsfc.nasa.gov/4720' },
  io: { file: 'images/bodies/io.jpg', credit: 'NASA Visualization Technology Applications and Development (VTAD)', source: 'https://science.nasa.gov/resource/io-3d-model/' },
  europa: { file: 'images/bodies/europa.jpg', credit: 'NASA Visualization Technology Applications and Development (VTAD)', source: 'https://science.nasa.gov/resource/europa-3d-model/' },
  ganymede: { file: 'images/bodies/ganymede.jpg', credit: 'NASA Visualization Technology Applications and Development (VTAD)', source: 'https://science.nasa.gov/resource/ganymede-3d-model/' },
  callisto: { file: 'images/bodies/callisto.jpg', credit: 'NASA Visualization Technology Applications and Development (VTAD)', source: 'https://science.nasa.gov/resource/callisto-3d-model/' },
  jupiter: { file: 'images/bodies/jupiter.jpg', credit: 'NASA Visualization Technology Applications and Development (VTAD)', source: 'https://science.nasa.gov/resource/jupiter-3d-model/' },
  saturn: { file: 'images/bodies/saturn.jpg', credit: 'NASA Visualization Technology Applications and Development (VTAD)', source: 'https://science.nasa.gov/resource/saturn-3d-model/' },
  mimas: { file: 'images/bodies/mimas.jpg', credit: 'NASA/JPL-Caltech/Space Science Institute/Lunar and Planetary Institute', source: 'https://science.nasa.gov/photojournal/color-maps-of-mimas-2014/' },
  tethys: { file: 'images/bodies/tethys.jpg', credit: 'NASA/JPL-Caltech/Space Science Institute/Lunar and Planetary Institute', source: 'https://science.nasa.gov/photojournal/color-maps-of-tethys-2014/' },
  dione: { file: 'images/bodies/dione.jpg', credit: 'NASA/JPL-Caltech/Space Science Institute/Lunar and Planetary Institute', source: 'https://science.nasa.gov/photojournal/color-maps-of-dione-2014/' },
  rhea: { file: 'images/bodies/rhea.jpg', credit: 'NASA/JPL-Caltech/Space Science Institute/Lunar and Planetary Institute', source: 'https://science.nasa.gov/photojournal/color-maps-of-rhea-2014/' },
  iapetus: { file: 'images/bodies/iapetus.jpg', credit: 'NASA/JPL-Caltech/Space Science Institute/Lunar and Planetary Institute', source: 'https://science.nasa.gov/photojournal/color-maps-of-iapetus-2014/' },
  enceladus: { file: 'images/bodies/enceladus.jpg', credit: 'NASA/JPL-Caltech/Space Science Institute/Lunar and Planetary Institute', source: 'https://science.nasa.gov/photojournal/color-maps-of-enceladus-2014/' },
};
// 球でない衛星の形：中心からの半径（1000km 単位）を、経度 lon 等分 × 緯度 lat 段（南極から北極）の格子で持つ。
// ハイペリオンは、NASA の惑星データ保管庫（PDS）にあるカッシーニの画像から作られた形のデータから作った
const MOON_SHAPES: Record<string, { lon: number; lat: number; r: number[]; credit: string; source: string }> = {
  hyperion: { ...(hyperionShape as { lon: number; lat: number; r: number[] }), credit: 'Thomas, P., Joseph, J., Ansty, T., Saturn Small Moon Shape Models V1.0, NASA Planetary Data System', source: 'https://sbn.psi.edu/pds/resource/saturnsatshapes.html' },
};
const COLORS: Record<string, string> = { mercury: '#b9b2a6', venus: '#e8c27a', earth: '#5aa9ff', mars: '#e0694a', jupiter: '#d9a066', saturn: '#e6d08a', uranus: '#9ad8de', neptune: '#6f8dff' };

/** 位置のデータがある機体か */
export function hasTrajectory(craft: Spacecraft): boolean {
  return Boolean(craft.trajectory && files[`../trajectories/${craft.id}.json`]);
}

export function trajectoryPayload(craft: Spacecraft) {
  const data = files[`../trajectories/${craft.id}.json`];
  if (!data) return undefined;
  const startAt = new Date(data.start).getTime();
  const endAt = new Date(data.end).getTime();
  const launch = craft.facts.launch_date?.value;
  return {
    name: craft.name.ja,
    start: data.start,
    // 打ち上げ日。あれば、打ち上げからの経過時間を出す
    launch: launch ? new Date(String(launch)).toISOString().slice(0, 10) : null,
    step: data.step_days,
    craft: data.craft,
    // 小惑星・彗星は、データに name があればそれ、なければ行き先の表示名。色は白っぽい灰色
    planets: data.planets.map((planet: any) => ({ name: planet.name ?? NAMES[planet.id] ?? destinationLabel(planet.id), color: COLORS[planet.id] ?? '#cfd3e6', path: planet.path, orbit: planet.orbit })),
    // 図の期間に入る、日まで分かるできごとだけ。at は「何点目か」（小数）
    events: (craft.events ?? [])
      .map((event) => ({ date: String(event.date), label: event.label }))
      .filter((event) => /^\d{4}-\d{2}-\d{2}$/.test(event.date) && new Date(event.date).getTime() >= startAt && new Date(event.date).getTime() <= endAt)
      // 位置は step_days おきなので、最後の点が終わりの日より少し前になることがある。終わりの日のできごとは最後の点に合わせる
      .map((event) => ({ label: event.label, date: event.date, at: Math.min((new Date(event.date).getTime() - startAt) / DAY / data.step_days, data.craft.length - 1) })),
  };
}

/** 第2幕（目的地のまわりを回る間の図）のデータがある機体か */
export function hasAround(craft: Spacecraft): boolean {
  return Boolean(craft.trajectory?.around && files[`../trajectories/${craft.id}-around.json`]);
}

/** 第1幕を立体の図にするデータ（太陽を中心に、第2幕と同じ形で取ったもの）がある機体か */
export function hasCruise(craft: Spacecraft): boolean {
  return Boolean((craft.trajectory as any)?.cruise && files[`../trajectories/${craft.id}-cruise.json`]);
}

/** 第2幕のデータ。中心の天体の赤道面で見た位置（1000km 単位）。探査機の点は [通し番号, x, y]（間引いてある）。
 *  kind が cruise のときは、第1幕を立体の図にするデータ（太陽を中心とした黄道面で見た位置。形は同じ） */
export function aroundPayload(craft: Spacecraft, kind: 'around' | 'cruise' = 'around') {
  const data = files[`../trajectories/${craft.id}-${kind}.json`];
  const conf: any = kind === 'cruise' ? (craft.trajectory as any)?.cruise : craft.trajectory?.around;
  if (!data || !conf) return undefined;
  const solar = data.center === 'sun';
  const stepDays = data.step_minutes / 1440;
  const startAt = new Date(data.start).getTime();
  const points: number[][] = data.craft;
  const lastT = points[points.length - 1][0];
  const launch = craft.facts.launch_date?.value;
  const bodies = data.bodies.map((body: any) => ({ name: body.name ?? NAMES[body.id] ?? destinationLabel(body.id), color: MOON_COLORS[body.id] ?? COLORS[body.id] ?? '#cfd3e6', skin: body.id, map: (conf.maps?.[body.id] ?? MOON_MAPS[body.id]) && { ...(conf.maps?.[body.id] ?? MOON_MAPS[body.id]), name: body.name ?? NAMES[body.id] ?? destinationLabel(body.id) }, radius: body.radius, shape: MOON_SHAPES[body.id], path: body.path, every: body.every, fine: body.fine, polar: true, orbit: body.orbit, quiet: (conf.bodies ?? []).some((item: any) => item.id === body.id && item.quiet) || undefined }));
  const perDayOf = Math.round(1 / stepDays);
  // 衛星の、ある時点の位置（円に沿って補う）
  const bodyAt = (body: any, t: number) => {
    const g = Math.min(t / body.every, body.path.length - 1.001), i = Math.floor(g), k = g - i;
    const [a, b] = [body.path[i], body.path[i + 1]];
    const ra = Math.hypot(a[0], a[1]), rb = Math.hypot(b[0], b[1]);
    let turn = Math.atan2(b[1], b[0]) - Math.atan2(a[1], a[0]);
    if (turn > Math.PI) turn -= 2 * Math.PI; else if (turn < -Math.PI) turn += 2 * Math.PI;
    const r = ra + (rb - ra) * k, angle = Math.atan2(a[1], a[0]) + turn * k;
    const rough = [r * Math.cos(angle), r * Math.sin(angle), (a[2] ?? 0) + ((b[2] ?? 0) - (a[2] ?? 0)) * k]; // 高さは、あれば（太陽を中心にした図の惑星）
    // 探査機がそばを通る前後は、細かく取った位置（fine。面からの高さも入る）を使う。端の1時間で、粗い位置からなめらかに移す
    const list = body.fine as { from: number; step?: number; path: number[][] }[] | undefined;
    if (!list?.length) return rough;
    let lo = 0, hi = list.length - 1;
    while (lo < hi) { const mid = (lo + hi + 1) >> 1; if (list[mid].from <= t) lo = mid; else hi = mid - 1; }
    // step：細かい位置の間隔（時刻の単位。省くと 1）
    const span = list[lo], every = span.step ?? 1, f = (t - span.from) / every, end = span.path.length - 1;
    if (f < 0 || f > end) return rough;
    const n = Math.min(end - 1, Math.floor(f)), q = f - n, pad = Math.max(1, perDayOf / 24) / every;
    const x = Math.max(0, Math.min(1, f / pad, (end - f) / pad)), w = x * x * (3 - 2 * x);
    return rough.map((v, c) => v + (span.path[n][c] + (span.path[n + 1][c] - span.path[n][c]) * q - v) * w);
  };
  // できごとは日付しか分からないので、その日のうちのどの時刻で止めるかを決める：
  // 名前に衛星が出てくれば、その衛星（または軌道の輪）にいちばん近づいた時刻。なければ正午。最後の日は最後の点
  const perDay = Math.round(1 / stepDays);
  // slow：その前後だけ再生をゆっくりにする見せ場（位置のある衛星のそばを通るとき、環のすきまをくぐるとき）。
  // span は前後の長さ、min はいちばん遅い所での速さの割合
  type Stop = { at: number; slow?: { span: number; min: number; rings?: boolean; lead?: boolean }; plume?: string; probe?: string };
  const eventAt = (label: string, day0: number): Stop => {
    if (day0 + perDay >= lastT) return { at: lastT };
    const inDay = points.filter((p) => p[0] >= day0 && p[0] < day0 + perDay);
    const body = bodies.find((b: any) => label.includes(b.name));
    // 切り離した子機と衛星の名前が両方あれば、子機がその衛星に着いた時刻（距離が縮まらなくなる所）。
    // その前の半日は再生をゆっくりにして、探査機カメラで子機を追う
    const probe = (data.probes ?? []).find((item: any) => item.name && label.includes(item.name));
    if (probe && body?.path) {
      // 衛星の細かい位置（1km 単位、高さ入り）がある時間帯なら、中心からの距離が 1.5km 以内まで縮まった所（地表に着いた所）。
      // なければ、面の上での距離が 300km 以内まで縮まった所（大気に入って降下を始めるころになる）
      const end = probe.from + probe.path.length - 1, exact = (body.fine ?? []).some((f: any) => end >= f.from && end <= f.from + f.path.length - 1);
      const far = probe.path.map((p: number[], n: number) => { const m = bodyAt(body, probe.from + n); return exact ? Math.hypot(p[0] - m[0], p[1] - m[1], (p[2] ?? 0) - (m[2] ?? 0)) : Math.hypot(p[0] - m[0], p[1] - m[1]); });
      const least = Math.min(...far), n = far.findIndex((d: number) => d <= least + (exact ? 0.0015 : 0.3));
      return { at: Math.min(probe.from + n, lastT), slow: { span: perDay * 0.5, min: 0.03, lead: true }, probe: probe.name };
    }
    if (!body && inDay.length > 0 && data.rings) {
      // その日に環より内側まで近づくなら、いちばん近づいた時刻
      const dist = (p: number[]) => Math.hypot(p[1], p[2], p[3] ?? 0);
      const closest = inDay.reduce((best, p) => (dist(p) < dist(best) ? p : best));
      if (dist(closest) < data.rings[1]) {
        // 環の内側の端より中心寄りで環の面を通るなら（すきまをくぐるなら）、面を通る時刻
        for (let i = 0; i < inDay.length - 1; i++) {
          const [a, b] = [inDay[i], inDay[i + 1]];
          if (a[3] !== undefined && a[3] * b[3] <= 0 && dist(a) < data.rings[0] * 1.2 && a[3] !== b[3]) return { at: Math.round(a[0] + ((b[0] - a[0]) * a[3]) / (a[3] - b[3])), slow: { span: perDay * 0.15, min: 0.0015, rings: true } };
        }
        return { at: closest[0] };
      }
    }
    if (!body || inDay.length === 0) return { at: day0 + perDay / 2 };
    const ringR = Math.hypot(body.orbit[0][0], body.orbit[0][1]);
    const gap = (p: number[]) => {
      if (!body.path) return Math.abs(Math.hypot(p[1], p[2]) - ringR);
      const at = bodyAt(body, p[0]);
      return Math.hypot(p[1] - at[0], p[2] - at[1], (p[3] ?? 0) - at[2]);
    };
    const rough = inDay.reduce((best, p) => (gap(p) < gap(best) ? p : best))[0];
    if (!body.path) return { at: rough };
    // 位置のある衛星：記録の点と点のあいだも調べて、いちばん近づく時刻で止める（できごとの名前を、最接近のときに出す）
    let best = rough, bestGap = Infinity;
    for (let t = Math.max(0, rough - 6); t <= Math.min(lastT, rough + 6); t += 0.01) {
      const c = craftAt(t), m = bodyAt(body, t), g = Math.hypot(c[0] - m[0], c[1] - m[1], c[2] - m[2]);
      if (g < bestGap) { bestGap = g; best = t; }
    }
    // 名前に「噴出」があれば、そのあいだだけ衛星に噴出を描く。名前を出すのは、最接近のあと、探査機カメラに噴出が映りはじめる所：
    // 探査機が衛星の南側（噴出のある側）にいて、衛星がカメラの視野（1.0 ラジアン）の3割の半径（0.3 ラジアン）より小さく映るまで離れた時刻。30分以内に見つからなければ、最接近
    if (label.includes('噴出') && body.radius) {
      for (let t = best; t <= Math.min(lastT, best + 3); t += 0.01) {
        const c = craftAt(t), m = bodyAt(body, t), g = Math.hypot(c[0] - m[0], c[1] - m[1], c[2] - m[2]);
        if (c[2] < m[2] && body.radius / g <= Math.sin(0.3)) return { at: Math.round(Math.max(best, t - 0.4 / (stepDays * 1440)) * 100) / 100, plume: body.name }; // その 0.4分前（図の時刻で。カッシーニの E3 では、×1 の再生で約0.3秒前）
      }
    }
    return { at: Math.round(best * 100) / 100, plume: label.includes('噴出') ? body.name : undefined };
  };
  const craftAt = (t: number) => {
    let lo = 0, hi = points.length - 1;
    while (hi - lo > 1) { const mid = (lo + hi) >> 1; if (points[mid][0] <= t) lo = mid; else hi = mid; }
    const [a, b] = [points[lo], points[hi]], k = Math.max(0, Math.min(1, (t - a[0]) / (b[0] - a[0] || 1)));
    return [a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k, (a[3] ?? 0) + ((b[3] ?? 0) - (a[3] ?? 0)) * k];
  };
  // フライバイ（図で衛星を光らせ、名前を出し、再生をゆっくりにする通過）：
  // （1）公式の一覧（conf.flybys。狙ったフライバイ）にある回。code は出典の番号。一覧の時刻の前後で、いちばん近づく時刻を求める
  // （2）一覧にない通過でも、表面から NEAR_ALT（5000km）以内まで近づいた回（番号なし）
  // 一覧がない図では、これまでどおり 中心から NEAR（2万km）以内に近づいた回
  const NEAR = 20, NEAR_ALT = 5;
  const passes: { t: number; name: string; code?: string }[] = [];
  const gapOf = (body: any, t: number) => { const c = craftAt(t), m = bodyAt(body, t); return Math.hypot(c[0] - m[0], c[1] - m[1], c[2] - m[2]); };
  const closestNear = (body: any, t0: number, half: number) => {
    let best = t0, least = Infinity;
    for (let t = Math.max(0, t0 - half); t <= Math.min(lastT, t0 + half); t += 0.02) { const g = gapOf(body, t); if (g < least) { least = g; best = t; } }
    return { t: best, gap: least };
  };
  const listed: any[] = conf.flybys ?? [];
  for (const item of listed) {
    const body = bodies.find((b: any) => b.skin === item.body && b.path);
    if (!body) continue;
    // 出典の時刻は「時:分」か「時:分:秒」（秒が 60 と書かれた行もある）
    const [hh, mm, ss] = String(item.time ?? '12:00').split(':').map(Number);
    const t0 = (Date.parse(`${String(item.date)}T00:00:00Z`) + ((hh * 60 + mm) * 60 + (ss || 0)) * 1000 - startAt) / DAY / stepDays;
    if (!(t0 >= 0 && t0 <= lastT)) continue;
    // 時刻のない行は、その日のうちで探す。番号（name）のない行は、狙っていない通過
    passes.push({ t: closestNear(body, t0, item.time ? 6 : perDay / 2).t, name: body.name, code: item.name ? String(item.name) : undefined });
  }
  for (const body of bodies.filter((b: any) => b.path && (listed.length ? b.radius : !b.quiet))) {
    const reach = listed.length ? body.radius + NEAR_ALT : NEAR;
    const push = (t: number) => {
      if (t <= points[0][0] + 1) return; // 図のはじめがいちばん近い（そこから離れていく）のは、出発。フライバイに数えない
      if (!listed.length) { passes.push({ t, name: body.name }); return; }
      const near = closestNear(body, t, 1.5);
      if (near.gap - body.radius <= NEAR_ALT && !passes.some((p) => p.name === body.name && Math.abs(p.t - near.t) < 30)) passes.push({ t: near.t, name: body.name });
    };
    let best: { t: number; gap: number } | undefined;
    for (let i = 0; i < points.length - 1; i++) {
      const [a, b] = [points[i], points[i + 1]];
      for (let t = a[0]; t < b[0]; t++) {
        const k = (t - a[0]) / (b[0] - a[0]);
        const at = bodyAt(body, t);
        const gap = Math.hypot(a[1] + (b[1] - a[1]) * k - at[0], a[2] + (b[2] - a[2]) * k - at[1], (a[3] ?? 0) + ((b[3] ?? 0) - (a[3] ?? 0)) * k - at[2]);
        if (gap < reach + (listed.length ? 3 : 0)) { if (!best || gap < best.gap) best = { t, gap }; } // 時刻1つ分のきざみで粗く拾い、あとで細かく調べる
        else if (best) { push(best.t); best = undefined; }
      }
    }
    if (best) push(best.t);
  }
  passes.sort((a, b) => a.t - b.t);
  // フライバイの時間帯（再生をゆっくりにする）：衛星までの距離が「半径の NEAR_RADII 倍」より近いあいだ。
  // 衛星の見かけの大きさは 距離÷半径 で決まるので、どの衛星でも同じ大きさに見えはじめる所から始まる（タイタン 約5万km、エンケラドス 約5000km）。
  // それより遠くを通るだけの回は、「いちばん近づいた距離の FAR_TIMES 倍」まで広げる。通過の前後を 0.1 きざみで調べる
  const NEAR_RADII = 20, FAR_TIMES = 2, SLOW_NEAR = 20; // SLOW_NEAR：半径の分からない衛星の範囲
  const slows: { from: number; to: number; mid: number; name: string; code?: string; rough?: boolean }[] = [];
  for (const pass of passes) {
    const body = bodies.find((b: any) => b.name === pass.name);
    const gapAt = (t: number) => { const c = craftAt(t), m = bodyAt(body, t); return Math.hypot(c[0] - m[0], c[1] - m[1], c[2] - m[2]); };
    // いちばん近づく時刻を細かく探す（pass.t は時刻1つ分のきざみ）
    let least = Infinity, mid = pass.t;
    // 太陽を中心にした図：探査機の点がまばらなので、上で粗く拾った時刻は半日ほどずれることがある（遠くを通る木星）。
    // その回の細かい位置（最接近の前後を1分おきに持っている）が近くにあれば、その中で探す
    const exact = solar ? (body.fine ?? []).find((f: any) => pass.t >= f.from - 150 && pass.t <= f.from + (f.path.length - 1) * (f.step ?? 1) + 150) : undefined;
    if (exact) { const end = exact.from + (exact.path.length - 1) * (exact.step ?? 1); for (let t = exact.from; t <= end; t += 0.02) { const g = gapAt(t); if (g < least) { least = g; mid = t; } } }
    else for (let t = Math.max(0, pass.t - 2); t <= Math.min(lastT, pass.t + 2); t += 0.02) { const g = gapAt(t); if (g < least) { least = g; mid = t; } }
    for (let t = Math.max(0, mid - 0.02), end = Math.min(lastT, mid + 0.02); t <= end; t += 0.0005) { const g = gapAt(t); if (g < least) { least = g; mid = t; } }
    const reach = Math.max(body.radius ? body.radius * NEAR_RADII : SLOW_NEAR, least * FAR_TIMES);
    // いちばん近づく時刻から前と後ろへ、範囲を出る所までたどる
    // 範囲の上限：衛星は前後 80（約13時間）。太陽を中心にした図は、遠くを通る回（木星は約1000万km）でも惑星が通り過ぎるのが見えるように、前後 4000（約28日）まで
    const WIDEST = solar ? 4000 : 80;
    let from = mid, to = mid;
    while (from - 0.1 >= Math.max(0, mid - WIDEST) && gapAt(from - 0.1) < reach) from -= 0.1;
    while (to + 0.1 <= Math.min(lastT, mid + WIDEST) && gapAt(to + 0.1) < reach) to += 0.1;
    slows.push({ from: Math.round(from * 100) / 100, to: Math.round(to * 100) / 100, mid: Math.round(mid * 10000) / 10000, name: pass.name, code: pass.code, rough: !(body.fine ?? []).some((f: any) => mid >= f.from && mid <= f.from + (f.path.length - 1) * (f.step ?? 1)) || undefined }); // rough：細かい位置がない回（3万km より遠くを通る回）。距離は数千km ずれるので、図に出さない // mid：いちばん近づく時刻
  }
  // 子機が衛星に着いて終わるとき：細かい位置のない所では、図の衛星は環の面の上（高さ 0）に描くので、そのままだと子機が衛星から上下にずれた所に着く。
  // 最後の2日で、子機の高さを少しずつ、図の衛星の高さへ寄せて、衛星の絵の所に着くようにする
  const landed = (probe: any): number[][] => {
    const end = probe.path.length - 1, lastP = probe.path[end];
    const target = bodies.find((b: any) => { if (!b.path) return false; const m = bodyAt(b, probe.from + end); return Math.hypot(lastP[0] - m[0], lastP[1] - m[1]) < 10; });
    if (!target) return probe.path;
    // 着く時刻に衛星の細かい位置があれば、子機も衛星も実際の位置なので、寄せない
    if ((target.fine ?? []).some((f: any) => probe.from + end >= f.from && probe.from + end <= f.from + f.path.length - 1)) return probe.path;
    const ramp = perDay * 2;
    const lift = lastP[2] - (bodyAt(target, probe.from + end)[2] ?? 0); // 着く時刻に、図の衛星がある高さとの差（細かい位置があれば実際の高さ、なければ 0）
    return probe.path.map((p: number[], n: number) => { const x = Math.max(0, 1 - (end - n) / ramp), w = x * x * (3 - 2 * x); return [p[0], p[1], Math.round((p[2] - lift * w) * 100) / 100]; });
  };
  // エンジンを噴射した時間帯。done のある噴射（太陽を中心にした図）は、その終わりで図を終える
  const burns: any[] = ((solar ? conf.burns : (craft.trajectory as any)?.cruise?.burns) ?? []).map((item: any) => { const [hh, mm] = String(item.time ?? '00:00').split(':').map(Number); const from = (Date.parse(`${new Date(String(item.date)).toISOString().slice(0, 10)}T00:00:00Z`) + (hh * 60 + mm) * 60000 - startAt) / DAY / stepDays; return { from, to: from + Number(item.minutes) / (stepDays * 1440), label: String(item.label), brake: Boolean(item.brake), done: item.done ? String(item.done) : undefined, date: new Date(String(item.date)).toISOString().slice(0, 10) }; }).filter((item: any) => item.to > 0 && item.from < lastT);
  const TAIL_MINUTES = 20; // 噴射の終わりから、図の終わり（終わりの言葉を出す所）までの時間。図は、ここを ×1 で1秒かけて進む
  const closing = solar ? burns.find((item) => item.done && item.to <= lastT) : undefined;
  const events = (craft.events ?? [])
      .map((event) => ({ date: String(event.date), label: event.label, watch: (event as any).watch_from ? String((event as any).watch_from) : undefined, graze: (event as any).show_before === 'ring_crossing' }))
      .filter((event) => /^\d{4}-\d{2}-\d{2}$/.test(event.date) && new Date(event.date).getTime() >= startAt && new Date(event.date).getTime() <= new Date(data.end).getTime())
      .map((event) => {
        const stop = eventAt(event.label, Math.round((new Date(event.date).getTime() - startAt) / DAY / stepDays));
        // 噴射で終える図：噴射と同じ日のできごとは、噴射がはじまる直前（図の時刻で1分前）に名前を出す
        const lit = closing && closing.date === event.date ? closing.from - 1 / (stepDays * 1440) : undefined;
        // watch_from：このできごとを選んだときの移動先の日付（その日のはじめ。できごとの手前の場面から見せたいとき）
        const go = event.watch && /^\d{4}-\d{2}-\d{2}$/.test(event.watch) ? Math.max(0, (new Date(event.watch).getTime() - startAt) / DAY / stepDays) : undefined;
        // show_before: ring_crossing：その日よりあとで、はじめて環の外側のふちのそば（外側の端の 1.2 倍まで）で環の面を通る、10分前の、さらに再生で2秒前（early。画面の側で時刻に直す）に名前を出す
        if (event.graze && data.rings) {
          const day0 = Math.round((new Date(event.date).getTime() - startAt) / DAY / stepDays);
          for (let i = 0; i < points.length - 1; i++) {
            const [a, b] = [points[i], points[i + 1]], r = Math.hypot(a[1], a[2]);
            if (a[0] < day0 || a[3] === undefined || a[3] === b[3] || a[3] * b[3] > 0 || r < data.rings[1] || r > data.rings[1] * 1.2) continue;
            return { label: event.label, date: event.date, at: Math.min(Math.round(a[0] + ((b[0] - a[0]) * a[3]) / (a[3] - b[3])) - 10 / (stepDays * 1440), lastT), go, early: 2, slow: undefined, plume: undefined, probe: undefined };
          }
        }
        return { label: event.label, date: event.date, at: Math.min(lit ?? stop.at, lastT), go, slow: stop.slow, plume: stop.plume, probe: stop.probe };
      });
  const flybys = passes.map((p) => p.t);
  // 第1幕（太陽を中心にした図）が、着いた日の途中まで見せるとき：第2幕は、その時刻から始める。それより前のできごとは、第1幕の側で見せる
  const cruiseConf: any = (craft.trajectory as any)?.cruise;
  const joinAt = (() => { // 第1幕の終わりが、第2幕のデータの何番めの時刻にあたるか
    const first = files[`../trajectories/${craft.id}-cruise.json`], next = files[`../trajectories/${craft.id}-around.json`];
    if (!cruiseConf?.end_time || !first || !next || String(first.end) !== String(next.start)) return 0;
    const [hh, mm] = String(cruiseConf.end_time).split(':').map(Number);
    return (hh * 60 + mm) / next.step_minutes;
  })();
  // 第2幕を始める時刻：第1幕を噴射の終わり（done）で終えるなら、その噴射がはじまる時刻。なければ、第1幕のデータの終わり
  const begin = solar ? 0 : (() => {
    const done = joinAt ? (cruiseConf.burns ?? []).find((item: any) => item.done && new Date(String(item.date)).toISOString().slice(0, 10) === String(data.start)) : undefined;
    if (!done) return joinAt;
    const [hh, mm] = String(done.time ?? '00:00').split(':').map(Number);
    return Math.min(joinAt, (hh * 60 + mm) / data.step_minutes); // 噴射がはじまる所から、少しくり返して見せる（第1幕とのつながりが分かるように）
  })();
  const closeFrom = conf.closeup_from ? Math.round((new Date(String(conf.closeup_from)).getTime() - startAt) / DAY / stepDays) : undefined;
  // 平らな図の広さは、静かな衛星（quiet）をのぞいた、いちばん外の衛星の軌道で決める（遠いイアペトゥスに合わせると、探査機の道すじが小さくなる）
  const maxOrbit = Math.max(...bodies.filter((b: any) => !b.quiet).map((b: any) => Math.max(...b.orbit.map((p: number[]) => Math.hypot(p[0], p[1])))));
  // 到着（太陽を中心にした図の終わり）：目的地の天体に寄っていって、第2幕の最初の眺めにつなげる。
  // 天体の極の向き（環の面の向き）は、同じ時刻の2つの向き（天体から見た探査機と太陽）を、第2幕のデータ（環の面が基準）とこの図（黄道面が基準）で見比べて求める
  let arrive: { name: string; from: number; near: number; pole: number[]; up?: number[]; axes?: number[][]; moons?: { name: string; color: string; radius?: number; from: number; every: number; path: number[][]; orbit: number[][] }[]; rings: number[]; ring?: { file: string; from: number; to: number } } | undefined;
  const destId = craft.trajectory?.around?.center, nextData = solar ? files[`../trajectories/${craft.id}-around.json`] : undefined;
  const dest = solar && destId ? bodies.find((b: any) => b.skin === destId && b.path) : undefined;
  if (dest && nextData?.rings && nextData.craft?.length && nextData.sun?.path?.length && nextData.start === String(data.end)) {
    const sub = (a: number[], b: number[]) => a.map((v, n) => v - (b[n] ?? 0)), cross3 = (a: number[], b: number[]) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
    const unit3 = (a: number[]) => { const l = Math.hypot(...a) || 1; return a.map((v) => v / l); };
    const triad = (u: number[], v: number[]) => { const e1 = unit3(u), e3 = unit3(cross3(u, v)); return [e1, cross3(e3, e1), e3]; };
    const gapAt = (t: number) => Math.hypot(...sub(craftAt(t), bodyAt(dest, t)));
    // 見比べる時刻は、第2幕のデータの最初の点（第1幕では、終わりから joinAt だけ前）
    const t0 = lastT - joinAt, then = bodyAt(dest, t0);
    const A = triad(nextData.craft[0].slice(1, 4), nextData.sun.path[0]), B = triad(sub(craftAt(t0), then), then.map((v: number) => -v));
    const pole = unit3([0, 1, 2].map((n) => A[0][2] * B[0][n] + A[1][2] * B[1][n] + A[2][2] * B[2][n]));
    const NEAR = 15000; // この距離（1500万km）まで近づいたら、到着の場面に入る
    let from = lastT; while (from - 10 > 0 && gapAt(from - 10) < NEAR) from -= 10;
    // 逆に、黄道面の北を、第2幕の向き（環の面が基準）で表したもの。第2幕の出だしを、第1幕と同じ「黄道面が水平」の眺めにするのに使う
    const up = unit3([0, 1, 2].map((n) => B[0][2] * A[0][n] + B[1][2] * A[1][n] + B[2][2] * A[2][n]));
    // 目的地の衛星（近づいていく場面に出す）：目的地を中心にした位置（`<id>-approach.json`。環の面の x, y）を、この図の向きに直して、目的地の位置に足して描く
    const approach = files[`../trajectories/${craft.id}-approach.json`];
    const axes = [0, 1].map((c) => unit3([0, 1, 2].map((n) => A[0][c] * B[0][n] + A[1][c] * B[1][n] + A[2][c] * B[2][n])).map((v) => Math.round(v * 1e5) / 1e5)); // 環の面の x, y の向き
    const moonFrom = approach ? (new Date(approach.start).getTime() - startAt) / DAY / stepDays : 0;
    const moons = approach && approach.center === destId && approach.step_minutes === data.step_minutes
      ? approach.bodies.filter((b: any) => b.path?.length > 1).map((b: any) => ({ name: b.name ?? NAMES[b.id] ?? destinationLabel(b.id), color: MOON_COLORS[b.id] ?? COLORS[b.id] ?? '#cfd3e6', radius: b.radius, from: moonFrom, every: b.every, path: b.path, orbit: b.orbit }))
      : undefined;
    // 衛星の位置は、この図の向き（黄道面の x, y, z。目的地からの差）に直して、目的地の天体に持たせる
    if (moons) {
      const turn = (p: number[]) => [0, 1, 2].map((n) => Math.round((p[0] * axes[0][n] + p[1] * axes[1][n]) * 10) / 10);
      (dest as any).moons = moons.map((m: any) => ({ ...m, fade: 20, path: m.path.map(turn), orbit: m.orbit.map(turn) }));
    }
    arrive = { name: dest.name, from, near: NEAR, pole: pole.map((v) => Math.round(v * 1e5) / 1e5), up: up.map((v) => Math.round(v * 1e5) / 1e5), rings: nextData.rings, ring: RING_MAPS[destId!] };
  }
  // 探査機が行く範囲よりずっと外を回る惑星（軌道のいちばん内側が、探査機のいちばん遠い所の 1.3 倍より外）：軌道の点線は、平らな図（2D）だけに描く。
  // 立体の図では、遠くの大きな輪が画面を横切るだけになるため
  if (solar) {
    const reachMax = Math.max(...data.craft.map((row: number[]) => Math.hypot(row[1], row[2], row[3] ?? 0)));
    for (const b of bodies as any[]) if (b.orbit?.length && Math.min(...b.orbit.map((q: number[]) => Math.hypot(q[0], q[1]))) > reachMax * 1.3) b.outer = true;
  }
  // フライバイの場面に出す、惑星の衛星（`<id>-moons.json`。惑星を中心にした黄道面の x, y, z）。フライバイの日の前後だけ出す（out：終わりでもうすくして消す）
  const moonSets = solar ? files[`../trajectories/${craft.id}-moons.json`] : undefined;
  for (const group of moonSets?.groups ?? []) {
    const home: any = bodies.find((b: any) => b.skin === group.center && b.path);
    if (!home) continue;
    const from = (new Date(group.start).getTime() - startAt) / DAY / stepDays, days = (new Date(group.end).getTime() - new Date(group.start).getTime()) / DAY;
    home.moons = [...(home.moons ?? []), ...group.bodies.filter((b: any) => b.path?.length > 1).map((b: any) => ({
      name: b.name ?? NAMES[b.id] ?? destinationLabel(b.id), skin: b.id, map: MOON_MAPS[b.id] && { ...MOON_MAPS[b.id], name: b.name ?? NAMES[b.id] ?? destinationLabel(b.id) }, label: ((craft.trajectory as any)?.cruise?.moons ?? []).some((g: any) => g.center === group.center && (g.bodies ?? []).some((m: any) => m.id === b.id && m.label)) || undefined, color: MOON_COLORS[b.id] ?? COLORS[b.id] ?? '#cfd3e6', radius: b.radius,
      from, every: (b.step_hours * 60) / data.step_minutes, fade: Math.min(20, days * 0.15), out: true, path: b.path, orbit: b.orbit,
    }))];
  }
  return {
    name: craft.name.ja,
    start: data.start,
    arrive,
    // エンジンを噴射した時間帯（図の右上に出す）
    burns: burns.map((item: any) => ({ from: item.from, to: item.to, label: item.label, brake: item.brake || undefined })),
    finish: closing ? { from: closing.to, at: Math.min(lastT, closing.to + TAIL_MINUTES / (stepDays * 1440)), label: closing.done, date: closing.date } : undefined, // 図を終える時刻と、そこで出す言葉
    begin: begin || undefined, // 図を始める時刻（省くと 0）
    // 出だしの眺めの「上」：第1幕の終わりの噴射をくり返して見せるあいだは、第1幕と同じ黄道面の北を上にし、噴射のあと、環の面の北へ移す
    upFrom: !solar && begin && burns.length ? { up: (aroundPayload(craft, 'cruise') as any)?.arrive?.up as number[] | undefined, from: burns[0].to, to: burns[0].to + 180 / (stepDays * 1440) } : undefined,
    launch: solar && launch ? new Date(String(launch)).toISOString().slice(0, 10) : data.start, // 経過は、着いた日から数える（太陽を中心にした図は、打ち上げから）
    elapsedLabel: solar ? undefined : `${NAMES[data.center] ?? destinationLabel(data.center)}に着いてから`,
    plane: solar ? '黄道面' : '環の面', // 高さを測る面の呼び名
    base3d: solar ? 0.25 : undefined, // 立体の図の進み方（平らな図の何倍か。省くと 0.03）
    step: stepDays,
    timed: true,
    unitKm: 1000, // 位置の単位（km）。距離の目盛りを出す
    flybys,
    flybyNames: passes.map((p) => p.name),
    flybyCodes: passes.map((p) => p.code ?? ''), // 公式の番号（狙ったフライバイ）。番号のない回は空
    slows, // フライバイの時間帯（衛星まで、半径の20倍より近いあいだ）。再生をゆっくりにする
    // 最後の見せ場：この時刻から、環のすぐ外までが入る縮尺に寄る
    closeup: closeFrom !== undefined && data.rings ? { from: closeFrom, view: data.rings[1] * 1.9 } : undefined,
    vanish: Boolean(conf.ending),
    movie: conf.movie ? { file: `videos/${conf.movie.file}`, caption: String(conf.movie.caption ?? ''), credit: String(conf.movie.credit ?? ''), source: String(conf.movie.source_url ?? '') } : undefined, // 図の最後に続けて再生する動画
    craft: points,
    center: solar ? { name: '太陽', color: '#ffd866', radius: data.center_radius ?? 0, skin: 'sun', star: true } : { name: NAMES[data.center] ?? destinationLabel(data.center), color: COLORS[data.center] ?? '#cfd3e6', radius: data.center_radius ?? 0, skin: data.center, map: MOON_MAPS[data.center] && { ...MOON_MAPS[data.center], name: NAMES[data.center] ?? destinationLabel(data.center) }, ring: RING_MAPS[data.center] },
    rings: data.rings ?? null,
    tele: conf.camera?.fov_deg ? { name: String(conf.camera.name ?? '望遠カメラ'), fov: Number(conf.camera.fov_deg) } : undefined, // 写真を撮るときに切り替える望遠カメラ（視野は度）
    // 中心の天体から見た太陽の向き（長さ1）。every は、何点（step_minutes）ごとに1つあるか
    sun: data.sun ? { every: data.sun.step_days / stepDays, path: data.sun.path as number[][] } : undefined,
    planets: bodies,
    // 道すじの上で出す写真：撮影日しか分からないので、衛星の写真はその日にその衛星へいちばん近づいた時刻、ほかはその日のはじめに出す
    photos: (conf.photos ?? [])
      .map((photo: any) => {
        const day0 = Math.round((new Date(String(photo.date)).getTime() - startAt) / DAY / stepDays);
        const body = photo.near ? bodies.find((b: any) => b.skin === photo.near) : undefined;
        let at = day0;
        if (photo.time) { const [hh, mm] = String(photo.time).split(':').map(Number); at = day0 + (hh * 60 + mm) / (stepDays * 1440); }
        else if (body?.path) { let least = Infinity; for (let t = day0; t < day0 + perDay; t += 0.25) { const c = craftAt(t), m = bodyAt(body, t), g = Math.hypot(c[0] - m[0], c[1] - m[1], c[2] - m[2]); if (g < least) { least = g; at = t; } } }
        // できごとと同じ日に撮った写真は、できごとの名前が出るときに一緒に出す
        // （環のすきまへの突入は、名前を手前から出すので、その出はじめ。クライアントの EARLY と同じ割合）
        const event = events.find((item: any) => item.date === String(photo.date));
        // lead_minutes があれば、できごとのその分だけ前に、写真だけで出す
        const lead = Number(photo.lead_minutes ?? 0) / (stepDays * 1440);
        if (event) at = (event.slow?.rings ? event.at - event.slow.span * 0.1 : event.at) - lead;
        // target が惑星の衛星（月など）のときは、その惑星を target、衛星の名前を moon に入れる
        const host = bodies.find((b: any) => (b.moons ?? []).some((m: any) => m.skin === photo.target));
        const aim = host ?? bodies.find((b: any) => b.skin === (photo.target ?? photo.near));
        return { event: lead ? undefined : event?.label, target: aim?.name, moon: host?.moons.find((m: any) => m.skin === photo.target)?.name, at: Math.max(0, Math.min(at, lastT)), date: String(photo.date), file: `images/${photo.file}`, caption: photo.caption, credit: photo.credit, source: photo.source_url, id: photo.id, tele: photo.camera === 'narrow' || undefined, frame: photo.frame, group: (conf.photo_groups ?? []).find((g: any) => (g.photos ?? []).includes(photo.id))?.name };
      })
      .filter((photo: any) => photo.at > 0 && photo.at < lastT)
      .sort((a: any, b: any) => a.at - b.at),
    probes: (data.probes ?? []).map((probe: any) => {
      const item = conf.probes?.find((entry: any) => entry.id === probe.id), unitsOf = (iso: string) => (new Date(iso).getTime() - startAt) / DAY / stepDays;
      // relay：探査機が子機のデータを受信していた時間帯（図の時刻の単位）
      return { name: probe.name ?? probe.id, from: probe.from, path: landed(probe), note: item?.note, entry: item?.entry ? unitsOf(item.entry) : undefined, relay: item?.relay ? { from: unitsOf(item.relay.start), to: unitsOf(item.relay.end), note: item.relay.note } : undefined };
    }), // 途中で切り離した子機（切り離しから終わりまでの位置）
    seconds: solar ? 40 : 100, // ×1 で、最初から最後までにかける秒数
    trail: solar ? lastT * 2 : Math.round(60 / stepDays), // 明るく描く道すじの長さ（60日分。太陽を中心にした図は、はじめからの全部）
    // 図に入れる半径の下限：いちばん外の衛星の軌道が入る大きさ。太陽を中心にした図は、いちばん内側の2つめの軌道（地球のあたり）まで。そこから先は探査機の遠さに合わせて広がる
    viewMin: solar ? bodies.map((b: any) => Math.max(...b.orbit.map((p: number[]) => Math.hypot(p[0], p[1])))).sort((a: number, b: number) => a - b)[Math.min(1, bodies.length - 1)] * 1.2 : maxOrbit * 1.15,
    viewStart: data.rings ? data.rings[1] * 2.4 : undefined, // 最初は中心の天体と環が大きく見える縮尺から始める
    // 始める時刻より前のできごとと、第1幕の終わりの噴射と同じ日のできごと（第1幕で見せたもの）は出さない
    events: begin ? events.filter((event: any) => event.at > begin && !burns.some((item) => item.done && item.date === event.date)) : events,
  };
}
