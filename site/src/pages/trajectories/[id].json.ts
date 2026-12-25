// 旅の軌道のデータ。図を開いたときに初めて読み込む（site/src/components/TrajectoryMap.astro）。
// <id>.json は目的地までの旅、<id>-around.json は目的地のまわりを回る間（第2幕）。
import { type Spacecraft, loadAll } from '../../lib/data';
import { aroundPayload, hasAround, hasTrajectory, trajectoryPayload } from '../../lib/trajectory';

export function getStaticPaths() {
  const crafts = loadAll();
  return [
    ...crafts.filter(hasTrajectory).map((craft) => ({ params: { id: craft.id }, props: { craft, around: false } })),
    ...crafts.filter(hasAround).map((craft) => ({ params: { id: `${craft.id}-around` }, props: { craft, around: true } })),
  ];
}

export function GET({ props }: { props: { craft: Spacecraft; around: boolean } }) {
  const payload = props.around ? aroundPayload(props.craft) : trajectoryPayload(props.craft);
  return new Response(JSON.stringify(payload), { headers: { 'Content-Type': 'application/json; charset=utf-8' } });
}
