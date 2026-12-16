# Hunter Moji 獵人文字字型

由 `src/glyphVectors.ts` 的向量字圖產生的字型，字形與組字規則和網頁轉換器相同。

字圖骨架取自 [hiraharu2001/hunter-moji](https://github.com/hiraharu2001/hunter-moji)（MIT 授權，授權全文見 `font-src/LICENSE-hunter-moji`），
由 `scripts/generate_clean_glyph_vectors.py` 統一以圓頭圓角筆畫描成外框，取代舊版從截圖描出的字圖。

- `HunterMoji-Regular.ttf`：安裝到電腦使用。
- `HunterMoji-Regular.woff2`：網頁 `@font-face` 使用。
- `features.fea`：OpenType 組字規則（產生器輸出，勿手改）。
- `hunter-moji-map.json`：字形與轉換器字圖的對應，供測試使用。

## 輸入方式

- 平假名、片假名、半形片假名直接輸入；小字假名有獨立字形。
- 濁音、半濁音字直接顯示；任何假名後接 `゛`、`゜` 或結合用記號也會組成濁音。
- 轉換器支援的羅馬拼音都以連字（`ccmp`、`liga`、`calt`）呈現，例如 `ha n - ta`。
- 另外支援 `kya`、`sha`、`ja`、`cha`、`fa`、`va` 等拗音拼法與重複子音促音（`kitte`），只用在轉換器無法解析的拼法上。
- 半形空白寬度為 0（和轉換器一樣只當分隔），全形空白留一個字的空隙。
- 直排使用 `vert`／`vrt2`，濁音記號位置與轉換器直排相同。

字距等於轉換器預設的重疊 25；重疊 c 對應 `letter-spacing: calc((25 - c) * 2em / 160)`，並把 `word-spacing` 設成相反值。

## 重新產生與測試

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-font.txt
.venv\Scripts\python.exe scripts/generate_clean_glyph_vectors.py   # 只有改字形骨架或線寬時需要
.venv\Scripts\python.exe scripts/build_hunter_font.py
.venv\Scripts\python.exe scripts/test_hunter_font.py
```

產生器透過 Node.js 讀取 `src/glyphs.ts` 與 `src/glyphVectors.ts`，測試會用 HarfBuzz 排版並和 `parseInput` 的結果逐一比對（橫排與直排）。

獵人文字的原始設計屬於原作者與權利人，字型適合個人非商業使用。
