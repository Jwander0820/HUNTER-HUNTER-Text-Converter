// 讀入 JSON 字串陣列，輸出網頁轉換器 parseInput 的結果（字型測試用）。
import { parseInput } from "../src/converter.ts";

let input = "";
for await (const chunk of process.stdin) input += chunk;
const results = JSON.parse(input).map((text) => {
  try {
    const { layers, invalid } = parseInput(text);
    return { layers, invalid };
  } catch (error) {
    return { error: String(error) };
  }
});
process.stdout.write(JSON.stringify(results));
