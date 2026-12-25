// 全文検索用のデータ。ビルド時に、各機体のページに出している文章を1つの JSON にまとめる。
// 検索バーが、文字を入れたときに初めて読み込む（site/src/layouts/Base.astro）。
import { loadAll, visibleEdges, visibleOpenQuestions, visibleScience, withBase } from '../lib/data';

// 文章ではない項目（ID、出典の番号、ファイル名、座標など）
const SKIP = new Set(['alt', 'source', 'known_source', 'from', 'to', 'id', 'relation', 'destination', 'confirmed', 'file', 'credit', 'source_url', 'position', 'normal', 'region', 'date', 'year', 'found_year', 'known_year', 'when', 'matched']);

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

/** 指定した項目だけを取り出す（画面に出していない覚え書きを検索に入れないため） */
function pick(items: unknown[] | undefined, keys: string[]): unknown[] {
  return (items ?? []).map((item) => keys.map((key) => (item as Record<string, unknown>)[key]));
}
/** 出典の番号（s1 など）は、画面ではリンクになる記号なので検索用の文からは外す */
const clean = (text: string) => text.replace(/（?\bs\d+\b）?/g, '').replace(/\s+/g, ' ').trim();

export function GET() {
  const pages = loadAll().map((craft) => ({
    ja: craft.name.ja,
    href: withBase(`/spacecraft/${craft.id}/`),
    // [どの節か, 文章]
    // 画面に出している文章だけを入れる。進化系統・部品の note（根拠の覚え書き）は画面に出さないので入れない
    texts: [
      ...texts(Object.entries(craft.copy).filter(([key]) => !['onepoint', 'skills', 'achievements'].includes(key)).map(([, value]) => value)).map((text) => ['解説', text]),
      ...texts(craft.copy.onepoint).map((text) => ['ワンポイント解説', text]),
      ...texts(craft.copy.skills).map((text) => ['得意技', text]),
      ...texts(craft.copy.achievements).map((text) => ['業績', text]),
      ...texts(pick(craft.events, ['label', 'note'])).map((text) => ['旅の記録', text]),
      ...texts(pick(visibleEdges(craft), ['name', 'what'])).map((text) => ['進化系統', text]),
      ...texts([
        pick(visibleScience(craft), ['topic', 'known', 'question', 'answer']),
        pick(visibleOpenQuestions(craft), ['topic', 'found', 'question', 'planned']),
      ]).map((text) => ['探査のバトン', text]),
      ...texts(pick(craft.image?.model?.parts, ['name', 'text'])).map((text) => ['3Dモデルの部品', text]),
    ].map(([where, text]) => [where, clean(text)]).filter(([, text]) => text),
  }));
  return new Response(JSON.stringify(pages), { headers: { 'Content-Type': 'application/json; charset=utf-8' } });
}
