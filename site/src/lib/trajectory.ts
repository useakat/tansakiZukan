// 旅の軌道の図に渡すデータを作る。
// 位置は scripts/fetch_trajectory.py が NASA/JPL Horizons から取得した site/src/trajectories/<id>.json。
import type { Spacecraft } from './data';
import { destinationLabel } from './labels';

const files = import.meta.glob('../trajectories/*.json', { eager: true, import: 'default' }) as Record<string, any>;
const DAY = 24 * 3600 * 1000;
const NAMES: Record<string, string> = { mercury: '水星', venus: '金星', earth: '地球', mars: '火星', jupiter: '木星', saturn: '土星', uranus: '天王星', neptune: '海王星' };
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
