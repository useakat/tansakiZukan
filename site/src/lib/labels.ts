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
  sibling: '同型機',
  related: '関連',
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
};

export const FACT_LABELS: Record<string, string> = {
  launch_date: '打ち上げ日',
  launch_vehicle: 'ロケット',
  launch_site: '打ち上げ場所',
  destination: '目的地',
  end_date: '運用終了日',
  launch_mass_kg: '打ち上げ時の質量',
  cospar_id: '国際標識番号',
};

export function destinationLabel(id: string): string {
  return DESTINATION_LABELS[id] ?? id;
}
