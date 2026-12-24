// 図鑑データの選択肢（docs/schema.md）を表示用の日本語にする対応表

export const TYPE_LABELS: Record<string, string> = {
  flyby: 'フライバイ',
  orbiter: 'オービター',
  lander: 'ランダー',
  rover: 'ローバー',
  'sample-return': 'サンプルリターン',
  impactor: 'インパクター',
  atmospheric: '大気探査',
  'space-telescope': '宇宙望遠鏡',
  'earth-observation': '地球観測',
  'comms-nav': '通信・測位',
  'tech-demo': '技術実証',
  crewed: '有人',
};

// タイプの一言説明。詳細ページでバッジの横に出す
export const TYPE_DESCRIPTIONS: Record<string, string> = {
  flyby: '天体に止まらず、そばを通り過ぎながら観測する',
  orbiter: '天体のまわりを回り続けて、長い期間観測する',
  lander: '天体の表面に降りて、その場所で調べる',
  rover: '天体の表面に降りて、車輪で走り回って調べる',
  'sample-return': '天体の物質を採って、地球に持ち帰る',
  impactor: '天体に物をぶつけて、内部や反応を調べる',
  atmospheric: '天体の大気の中に入って調べる',
  'space-telescope': '宇宙空間から、遠くの星や銀河を観測する',
  'earth-observation': '地球のまわりを回って、地球を観測する',
  'comms-nav': '通信や位置の測定を支える',
  'tech-demo': '新しい技術を宇宙で試す',
  crewed: '人が乗って宇宙へ行く',
};

export const STATE_LABELS: Record<string, string> = {
  active: '運用中',
  cruise: '航行中',
  ended: '運用終了',
  partial: '一部成功',
  failed: '失敗',
  lost: '通信途絶',
};

export const RELATION_LABELS: Record<string, string> = {
  direct: '直系',
  tech: '技術継承',
  idea: 'アイデア継承',
  sibling: '同型機',
  related: '関連',
  carried: '相乗り',
};

export const DESTINATION_LABELS: Record<string, string> = {
  sun: '太陽',
  mercury: '水星',
  venus: '金星',
  'earth-orbit': '地球周回',
  moon: '月',
  mars: '火星',
  'asteroid-belt': '小惑星帯',
  jupiter: '木星',
  saturn: '土星',
  uranus: '天王星',
  neptune: '海王星',
  'pluto-kuiper': '冥王星・カイパーベルト',
  comet: '彗星',
  interstellar: '星間空間',
  'lagrange-l1': 'L1点',
  'lagrange-l2': 'L2点',
  heliocentric: '太陽周回',
  ryugu: 'リュウグウ',
  torifune: 'トリフネ',
  '1998-ky26': '1998 KY26',
  bennu: 'ベンヌ',
  itokawa: 'イトカワ',
  eros: 'エロス',
  mathilde: 'マチルド',
  braille: 'ブライユ',
  titan: 'タイタン',
  enceladus: 'エンケラドス',
};

export const FACT_LABELS: Record<string, string> = {
  launch_date: '打ち上げ日',
  launch_vehicle: 'ロケット',
  launch_site: '打ち上げ場所',
  destination: '目的地',
  arrival_date: '到着日',
  interstellar_date: '星間空間に入った日',
  end_date: '運用終了日',
  height_m: '高さ',
  width_m: '幅',
  mass_kg: '重さ',
  cospar_id: '国際標識番号',
};

/**
 * 目的地から地球まで、電波が片道で届くのにかかる時間。スタッツに出す。
 * 公式ページで確認できた目的地だけ書く。
 * saturn: NASA Cassini Quick Facts「One-way speed-of-light time from Saturn to Earth during orbital tour: Varied between 67 and 85 minutes」
 */
export const DESTINATION_SIGNAL: Record<string, { value: string; unit: string }> = {
  saturn: { value: '67〜85', unit: '分' },
};

export function destinationLabel(id: string): string {
  return DESTINATION_LABELS[id] ?? id;
}

/** 旅の記録から「その天体での出来事」を拾うための語。無い天体は表示名だけで探す。 */
const DESTINATION_KEYWORDS: Record<string, string[]> = {
  saturn: ['土星', 'タイタン', 'エンケラドス'],
  interstellar: ['星間空間', 'ヘリオポーズ', '太陽圏'],
};
export function destinationKeywords(id: string): string[] {
  return DESTINATION_KEYWORDS[id] ?? [destinationLabel(id)];
}
