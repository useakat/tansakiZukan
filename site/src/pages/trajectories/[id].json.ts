// 旅の軌道のデータ。図を開いたときに初めて読み込む（site/src/components/TrajectoryMap.astro）。
import { loadAll } from '../../lib/data';
import { hasTrajectory, trajectoryPayload } from '../../lib/trajectory';

export function getStaticPaths() {
  return loadAll().filter(hasTrajectory).map((craft) => ({ params: { id: craft.id }, props: { craft } }));
}

export function GET({ props }: { props: { craft: Parameters<typeof trajectoryPayload>[0] } }) {
  return new Response(JSON.stringify(trajectoryPayload(props.craft)), { headers: { 'Content-Type': 'application/json; charset=utf-8' } });
}
