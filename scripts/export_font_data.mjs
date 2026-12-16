// 匯出網頁轉換器目前使用的字圖對應與向量，供字型產生器使用。
// 直接 import src/glyphs.ts 與 src/glyphVectors.ts，確保字型規則與轉換器一致。
import { glyphMap, romajiTokens } from "../src/glyphs.ts";
import { glyphVectors } from "../src/glyphVectors.ts";

const data = {
  glyphMap: Object.fromEntries(Object.entries(glyphMap)),
  romajiTokens,
  glyphVectors,
};

process.stdout.write(JSON.stringify(data));
