/** Layout for the on-screen kana keyboard. Empty strings keep the gojūon grid aligned. */
export type KanaSet = {
  id: string;
  label: string;
  rows: readonly (readonly string[])[];
};

export const kanaSets: readonly KanaSet[] = [
  {
    id: "basic",
    label: "清音",
    rows: [
      ["あ", "い", "う", "え", "お"],
      ["か", "き", "く", "け", "こ"],
      ["さ", "し", "す", "せ", "そ"],
      ["た", "ち", "つ", "て", "と"],
      ["な", "に", "ぬ", "ね", "の"],
      ["は", "ひ", "ふ", "へ", "ほ"],
      ["ま", "み", "む", "め", "も"],
      ["や", "", "ゆ", "", "よ"],
      ["ら", "り", "る", "れ", "ろ"],
      ["わ", "", "を", "", "ん"],
    ],
  },
  {
    id: "voiced",
    label: "濁音・半濁音",
    rows: [
      ["が", "ぎ", "ぐ", "げ", "ご"],
      ["ざ", "じ", "ず", "ぜ", "ぞ"],
      ["だ", "ぢ", "づ", "で", "ど"],
      ["ば", "び", "ぶ", "べ", "ぼ"],
      ["ぱ", "ぴ", "ぷ", "ぺ", "ぽ"],
    ],
  },
  {
    id: "small",
    label: "小字與符號",
    rows: [
      ["ぁ", "ぃ", "ぅ", "ぇ", "ぉ"],
      ["ゃ", "", "ゅ", "", "ょ"],
      ["っ", "ー", ".", "", ""],
    ],
  },
];
