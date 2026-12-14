import fs from 'node:fs';
import path from 'node:path';
import { parse } from 'yaml';

// 公開前のプレビュー中は true。下書き（status: draft）と未確定の系統候補も表示する。
// 正式公開のときに false にすると、確認済みの機体と確定した系統だけが出る。
export const PREVIEW = true;

const DATA_DIR = path.resolve(process.cwd(), '../database/spacecraft');

export interface Fact {
  value: unknown;
  source: string;
  note?: string;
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
export interface Picture {
  file: string;
  credit: string;
  license: string;
  source_url: string;
  alt: string;
  focus?: string;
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
  events?: { date: string; label: string; source: string; note?: string; tag?: string }[];
  sources: Record<string, Source>;
  copy: {
    catchcopy: string;
    summary: string;
    skills: { name: string; description: string }[];
    onepoint: string;
    achievements: { text: string; first?: boolean; source: string }[];
  };
  lineage?: { inherits?: LineageEdge[] };
  image?: { main?: Picture | null; gallery?: Picture[] };
  links?: Record<'note' | 'articles' | 'books' | 'movies', LinkItem[] | undefined>;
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
      if (edge.from === id && edge.relation !== 'sibling') found.push({ craft, edge });
    }
  }
  return found;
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
