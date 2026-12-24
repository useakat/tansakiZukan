// 全文検索用のデータ。ビルド時に、各機体のページに出している文章を1つの JSON にまとめる。
// 検索バーが、文字を入れたときに初めて読み込む（site/src/layouts/Base.astro）。
import { loadAll, visibleEdges, visibleOpenQuestions, visibleScience, withBase } from '../lib/data';

// 文章ではない項目（ID、出典の番号、ファイル名、座標など）
const SKIP = new Set(['source', 'known_source', 'from', 'to', 'id', 'relation', 'destination', 'confirmed', 'file', 'credit', 'source_url', 'position', 'normal', 'region', 'date', 'year', 'found_year', 'known_year', 'when', 'matched']);

/** 値の中の文章（文字列）を、項目名を問わず順に集める */
function texts(value: unknown, out: string[] = []): string[] {
  if (typeof value === 'string') {
    const text = value.replace(/\s+/g, ' ').trim();
    if (text) out.push(text);
  } else if (Array.isArray(value)) {
    for (const item of value) texts(item, out);
  } else if (value && typeof value === 'object') {
    for (const [key, item] of Object.entries(value)) if (!SKIP.has(key)) texts(item, out);
  }
  return out;
}

export function GET() {
  const pages = loadAll().map((craft) => ({
    ja: craft.name.ja,
    href: withBase(`/spacecraft/${craft.id}/`),
    // [どの節か, 文章]
    texts: [
      ...texts(craft.copy).map((text) => ['解説', text]),
      ...texts(craft.events).map((text) => ['旅の記録', text]),
      ...texts(visibleEdges(craft)).map((text) => ['進化系統', text]),
      ...texts([visibleScience(craft), visibleOpenQuestions(craft)]).map((text) => ['探査のバトン', text]),
      ...texts(craft.image?.model?.parts).map((text) => ['3Dモデルの部品', text]),
    ],
  }));
  return new Response(JSON.stringify(pages), { headers: { 'Content-Type': 'application/json; charset=utf-8' } });
}
