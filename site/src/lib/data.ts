import fs from 'node:fs';
import path from 'node:path';
import { parse } from 'yaml';

// 公開前のプレビュー中は true。下書き（status: draft）と未確定の系統候補も表示する。
// 正式公開のときに false にすると、確認済みの機体と確定した系統だけが出る。
export const PREVIEW = true;

const DATA_DIR = path.resolve(process.cwd(), '../database/spacecraft');

export interface Fact {
  id?: string;
  value: unknown;
  source: string;
  note?: string;
  /** arrival_date 用。着いた天体が destination の先頭でないときに書く */
  at?: string;
}
export interface Source {
  url: string;
  title: string;
  publisher: string;
  official: boolean;
  accessed: string;
}
export interface LineageEdge {
  from: string;
  name?: string;
  relation: string;
  what?: string;
  note?: string;
  source?: string;
  confirmed: boolean;
}
/** まだ図鑑にない後継。相手が図鑑に入ったら、相手の inherits に移す。 */
export interface PendingSuccessor {
  to: string;
  name: string;
  relation: string;
  what?: string;
  note?: string;
  source?: string;
  confirmed: boolean;
}
/** 探査のバトン：前の機体が残した問いを、この機体がどう深めた・解いたか。答えた側のファイルに書く。 */
export interface ScienceLink {
  from: string;
  name?: string;
  destination?: string;
  /** 話題の名前（タイタン、エンケラドスなど）。1機に複数のバトンがあるとき、同じ話題を1つの流れにまとめる。 */
  topic?: string;
  known?: string;
  /** known の探査をした年（「1980年」「1990〜1992年」など）。画面で機体名の後ろに出す。 */
  known_year?: string;
  known_source?: string;
  question: string;
  /** answer の探査をした年。 */
  year?: string;
  answer: string;
  source?: string;
  note?: string;
  confirmed: boolean;
}
/** まだ誰も解いていない謎。謎を残した機体のファイルに書く。 */
export interface OpenQuestion {
  destination?: string;
  topic?: string;
  /** この機体が見つけたこと。前の機体から受けついだのではなく、この機体から始まった話題のときに書く。 */
  found?: string;
  found_year?: string;
  /** この謎を受けつぐ予定の、まだ打ち上げられていない機体。打ち上げ後は相手の follows に移す。 */
  planned?: { name: string; when?: string };
  question: string;
  background?: string;
  source: string;
  note?: string;
  confirmed: boolean;
}
export interface Picture {
  file: string;
  credit: string;
  license: string;
  source_url: string;
  alt: string;
  focus?: string;
  caption?: string;
}
export interface LinkItem {
  url: string;
  title: string;
  publisher?: string;
  author?: string;
  year?: number;
}
export interface Spacecraft {
  id: string;
  zukan_no?: number;
  status: 'draft' | 'reviewed';
  name: { ja: string; en: string; aliases?: string[] };
  agencies: string[];
  type: string[];
  state: string;
  facts: Record<string, Fact>;
  events?: { date: string; label: string; source: string; note?: string }[];
  /** 動く軌道図。位置のデータは scripts/fetch_trajectory.py が site/src/trajectories/<id>.json に作る */
  trajectory?: { horizons_id: string; start: string; end: string; step_days?: number; bodies?: (string | { id: string; horizons: string; name?: string })[]; source: string; note?: string; around?: { title: string; center: string; start: string; end: string; end_time?: string; step_minutes?: number; bodies?: { id: string; horizons: string; name?: string; ring_only?: boolean }[]; rings?: number[]; rings_source?: string; /** この日から、中心の天体に寄った縮尺にして、ゆっくり再生する（最後の見せ場） */ closeup_from?: string; /** 図の下に出す、見方のひとこと */ hint?: string; /** 最後に出す締めの文。書くと、最後に探査機の点が消える */ ending?: string; source: string; note?: string } };
  sources: Record<string, Source>;
  copy: {
    catchcopy: string;
    summary: string;
    skills: { name: string; description: string; used?: string }[];
    onepoint: string;
    achievements: { text: string; source: string; image?: Picture }[];
  };
  lineage?: { inherits?: LineageEdge[]; passes_to?: PendingSuccessor[] };
  science?: { follows?: ScienceLink[]; open?: OpenQuestion[] };
  image?: { main?: Picture | null; official?: Picture; gallery?: Picture[]; silhouette?: { credit: string; license: string; source_url: string; note?: string }; model?: { file: string; credit: string; license: string; source_url: string; camera?: string; parts?: { name: string; text?: string; position: string; normal?: string; source?: string; note?: string; region?: { box: number[]; nodes?: string[] }[] }[] } };
  links?: Record<'note' | 'articles' | 'books' | 'movies', LinkItem[] | undefined>;
}

export interface Entity {
  id: string;
  name: { ja: string; en: string };
}
/** ロケット・打ち上げ場所の種類。facts の項目名、定義ファイル、URL の対応。 */
export const ENTITY_KINDS = {
  rocket: { fact: 'launch_vehicle', file: '../database/rockets.yaml', label: 'ロケット', listTitle: 'このロケットで打ち上げられた機体' },
  site: { fact: 'launch_site', file: '../database/launch_sites.yaml', label: '打ち上げ場所', listTitle: 'ここから打ち上げられた機体' },
} as const;
export type EntityKind = keyof typeof ENTITY_KINDS;

export function loadEntities(kind: EntityKind): Entity[] {
  const file = path.resolve(process.cwd(), ENTITY_KINDS[kind].file);
  const raw = parse(fs.readFileSync(file, 'utf-8')) as Record<string, Omit<Entity, 'id'>>;
  return Object.entries(raw).map(([id, item]) => ({ id, ...item }));
}

/** そのロケット・打ち上げ場所を使った機体（打ち上げ日の古い順）。 */
export function craftsUsing(kind: EntityKind, id: string): Spacecraft[] {
  return loadAll().filter((craft) => craft.facts[ENTITY_KINDS[kind].fact]?.id === id);
}

/** facts の項目名から、詳細ページの URL を返す。id が無ければ undefined。 */
export function entityHref(factKey: string, fact: Fact): string | undefined {
  const kind = (Object.keys(ENTITY_KINDS) as EntityKind[]).find((key) => ENTITY_KINDS[key].fact === factKey);
  return kind && fact.id ? withBase(`/${kind}/${fact.id}/`) : undefined;
}

let cache: Spacecraft[] | undefined;

/** 表示対象の機体を、打ち上げ日の古い順に返す。 */
export function loadAll(): Spacecraft[] {
  if (cache) return cache;
  const items = fs
    .readdirSync(DATA_DIR)
    .filter((name) => name.endsWith('.yaml'))
    .map((name) => parse(fs.readFileSync(path.join(DATA_DIR, name), 'utf-8')) as Spacecraft)
    .filter((item) => PREVIEW || item.status === 'reviewed');
  items.sort((a, b) => String(a.facts.launch_date?.value ?? '').localeCompare(String(b.facts.launch_date?.value ?? '')));
  cache = items;
  return items;
}

export interface Successor {
  craft: Spacecraft;
  edge: LineageEdge;
}

/** この機体を inherits に挙げている機体（＝後継・派生）を逆引きする。 */
export function successorsOf(id: string): Successor[] {
  const found: Successor[] = [];
  for (const craft of loadAll()) {
    for (const edge of visibleEdges(craft)) {
      if (edge.from === id && edge.relation !== 'sibling' && edge.relation !== 'carried') found.push({ craft, edge });
    }
  }
  return found;
}

/** まだ図鑑にない後継（lineage.passes_to）。相手が図鑑に入り、相手の inherits にこの機体が書かれたら出さない。 */
export function pendingSuccessorsOf(craft: Spacecraft): PendingSuccessor[] {
  const registered = new Set(successorsOf(craft.id).map((item) => item.craft.id));
  return (craft.lineage?.passes_to ?? []).filter((edge) => (PREVIEW || edge.confirmed) && !registered.has(edge.to));
}

export function visibleEdges(craft: Spacecraft): LineageEdge[] {
  return (craft.lineage?.inherits ?? []).filter((edge) => PREVIEW || edge.confirmed);
}

/** "2014-12-03" → "2014年12月3日"、"2012-08" → "2012年8月" */
export function formatDate(value: unknown): string {
  const [y, m, d] = String(value).split('-').map(Number);
  if (!y) return String(value);
  return `${y}年` + (m ? `${m}月` : '') + (d ? `${d}日` : '');
}

/** 打ち上げから運用終了（運用中ならビルド日）までの年数。 */
export function operatingYears(craft: Spacecraft): number | undefined {
  const launch = craft.facts.launch_date?.value;
  if (!launch) return undefined;
  const end = craft.facts.end_date?.value;
  const from = new Date(String(launch)).getTime();
  const to = end ? new Date(String(end)).getTime() : Date.now();
  return Math.floor((to - from) / (365.25 * 24 * 3600 * 1000));
}

export function zukanNo(craft: Spacecraft): string {
  return craft.zukan_no ? String(craft.zukan_no).padStart(3, '0') : '---';
}

export function withBase(pathname: string): string {
  return import.meta.env.BASE_URL.replace(/\/$/, '') + pathname;
}

/** 目的地の ID 一覧（登場順）。図鑑の機体が1機でも向かった天体だけを返す。 */
export function destinationIds(): string[] {
  const ids = new Set<string>();
  for (const craft of loadAll()) for (const id of destinationsOf(craft)) ids.add(id);
  return [...ids];
}

export function destinationsOf(craft: Spacecraft): string[] {
  return (craft.facts.destination?.value as string[] | undefined) ?? [];
}

/** その天体に向かった機体（打ち上げ日の古い順）。 */
export function craftsVisiting(destination: string): Spacecraft[] {
  return loadAll().filter((craft) => destinationsOf(craft).includes(destination));
}

export function visibleScience(craft: Spacecraft): ScienceLink[] {
  return (craft.science?.follows ?? []).filter((link) => PREVIEW || link.confirmed);
}

export interface ScienceFollower {
  craft: Spacecraft;
  link: ScienceLink;
}

/** この機体が残した問いに答えた機体を逆引きする。 */
export function scienceFollowersOf(id: string): ScienceFollower[] {
  const found: ScienceFollower[] = [];
  for (const craft of loadAll()) {
    for (const link of visibleScience(craft)) if (link.from === id) found.push({ craft, link });
  }
  return found;
}

export function visibleOpenQuestions(craft: Spacecraft): OpenQuestion[] {
  return (craft.science?.open ?? []).filter((item) => PREVIEW || item.confirmed);
}

/** この機体に運ばれた機体（相手の inherits に relation: carried で挙がっている子機）を逆引きする。 */
export function passengersOf(id: string): Successor[] {
  const found: Successor[] = [];
  for (const craft of loadAll()) {
    for (const edge of visibleEdges(craft)) {
      if (edge.from === id && edge.relation === 'carried') found.push({ craft, edge });
    }
  }
  return found;
}
