// 旅の軌道のデータ。図を開いたときに初めて読み込む（site/src/components/TrajectoryMap.astro）。
// <id>.json は目的地までの旅、<id>-around.json は目的地のまわりを回る間（第2幕）。
import { type Spacecraft, loadAll } from '../../lib/data';
import { aroundPayload, hasAround, hasCruise, hasTrajectory, trajectoryPayload } from '../../lib/trajectory';

export function getStaticPaths() {
  const crafts = loadAll();
  return [
    ...crafts.filter(hasTrajectory).map((craft) => ({ params: { id: craft.id }, props: { craft, around: false } })),
    ...crafts.filter(hasAround).map((craft) => ({ params: { id: `${craft.id}-around` }, props: { craft, around: true } })),
    // <id>-cruise.json：目的地までの旅を、第2幕と同じ立体の図で出すデータ（太陽を中心）
    ...crafts.filter(hasCruise).map((craft) => ({ params: { id: `${craft.id}-cruise` }, props: { craft, around: true, cruise: true } })),
  ];
}

export function GET({ props }: { props: { craft: Spacecraft; around: boolean; cruise?: boolean } }) {
  const payload = props.around ? aroundPayload(props.craft, props.cruise ? 'cruise' : 'around') : trajectoryPayload(props.craft);
  return new Response(JSON.stringify(payload), { headers: { 'Content-Type': 'application/json; charset=utf-8' } });
}
