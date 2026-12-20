# HUNTER×HUNTER Text Converter｜獵人文字產生器

把日文假名或羅馬拼音轉成《HUNTER×HUNTER》的獵人文字，輸出透明背景的 PNG；另外提供可以安裝到電腦使用的獵人文字字型 **Hunter Moji**（TTF／WOFF2）。

**線上使用：<https://jwander0820.github.io/HUNTER-HUNTER-Text-Converter/>**

轉換全程在瀏覽器裡完成，輸入的文字和產生的圖片都不會上傳。

## 功能

- **輸入**：平假名、片假名、半形片假名、常見羅馬拼音音節，可以混用（例如 `kaあ`）。輸入會先做 Unicode NFKC 正規化，全形英字與分離的濁音符號也能辨識。
- **排列與字距**：橫排、直排；字距重疊 0–48 可調，並即時顯示目前字距下還能放幾個字圖。
- **輸出**：下載透明背景 PNG；瀏覽器支援時可以直接複製圖片到剪貼簿。可切換透明格線檢查背景，格線不會出現在圖片裡。
- **逐字對照**：預覽下方列出每個音節對應的字圖，方便核對拼字。
- **假名鍵盤**：清音、濁音・半濁音、小字與符號三組，沒有日文輸入法也能點選輸入。
- **錯誤提示**：無法辨識的字元會略過並列出，其餘照常轉換；超過尺寸上限時會提示並停用下載。
- **手機可用**：手機版面先顯示預覽，字形比例與桌面版相同。
- **字型**：同一套字圖做成的 Hunter Moji 字型，假名直接打字、羅馬拼音靠連字顯示（見下方〈獵人文字字型 Hunter Moji〉）。

不支援中文翻譯，也不會把漢字轉成假名。

## 輸入方式

```text
ha n - ta ha n - ta
テキストコンバータ
かわいいね-
pa pi pu pe po
```

- 假名可以連續輸入；羅馬拼音請用空格分開音節，例如 `ha n ta`。
- 長音用 `-`、`~` 或 `ー`。
- 小字假名可以直接輸入（`ぁ`、`っ`、`ゃ`…），或用 `la`／`xa`、`ltu`／`xtu`、`lya`／`xya` 這類拼法。
- 濁音、半濁音照一般拼法輸入（`ga`、`ji`、`pa`）。拗音可以直接打 `kya`、`sha`、`ja`、`cha` 這類拼法，也可以拆成 `ki lya` 或輸入 `きゃ`。`nya` 會照舊轉成 `ん や`，要打 `にゃ` 請用 `ni lya` 或 `にゃ`。

每次輸入最多 2,000 個字元、100 個字圖，圖片任一邊不超過 4,096 像素。可容納的字數取決於字距重疊：預設 25 可放 36 個字圖，48 可放 62 個。

## 獵人文字字型 Hunter Moji

字型檔放在 [`font/`](font/)：

| 檔案 | 用途 |
| --- | --- |
| [`HunterMoji-Regular.ttf`](font/HunterMoji-Regular.ttf) | 安裝到電腦，給 Word、繪圖軟體等使用 |
| [`HunterMoji-Regular.woff2`](font/HunterMoji-Regular.woff2) | 網頁 `@font-face` 使用 |

**安裝**：下載 `HunterMoji-Regular.ttf`，Windows 按右鍵選「安裝」，macOS 用「字體簿」打開後按「安裝」。安裝後字型名稱是 `Hunter Moji`。

**網頁使用**：

```css
@font-face {
  font-family: "Hunter Moji";
  src: url("HunterMoji-Regular.woff2") format("woff2");
}

.hunter {
  font-family: "Hunter Moji";
}
```

**使用說明**：

- 假名（含小字、半形片假名）直接輸入就是獵人文字；假名後面接 `゛`、`゜` 也會組成濁音、半濁音。
- 羅馬拼音用 OpenType 連字顯示，拼法和網頁轉換器相同，例如 `ha n - ta`、`kya`、`sha`。字型另外支援 `she`、`fa`、`va` 等外來語拼法與重複子音促音（`kitte`）。
- 還沒拼完的字母會顯示成小方框；半形空白寬度為 0（只當分隔），全形空白會留一個字的空隙。
- 直排請用支援 OpenType `vert` 的軟體，濁音記號會換到左下角，和網頁直排一致。
- 不套用 OpenType 組字的軟體，羅馬拼音可能只顯示小方框，這時改用假名輸入最穩。Word 可以試著在「字型 → 進階 → OpenType 功能」把連字設成「僅標準連字」。
- 字距等於網頁預設的重疊 25。要模擬其他重疊值 c，可設定 `letter-spacing: calc((25 - c) * 2em / 160)`，並把 `word-spacing` 設成相反值。

組字規則與更多細節見 [`font/README.md`](font/README.md)。

## 本機開發

需要 Node.js 24 與 pnpm 11.7.0（記錄於 `package.json`）。

```bash
pnpm install --frozen-lockfile
pnpm dev        # 開發伺服器
pnpm test       # 回歸測試（轉換器、介面、字圖）
pnpm build      # 型別檢查並建置到 dist/
pnpm preview    # 預覽建置結果
```

推送到 `master`（或 `main`）時，GitHub Actions 會先跑測試、建置，再部署到 GitHub Pages。

### 專案結構

```text
src/            網頁前端（轉換邏輯 converter.ts、字圖對應 glyphs.ts、字圖向量 glyphVectors.ts）
tests/          前端回歸測試與舊版 Python 工具測試
font/           Hunter Moji 字型與組字規則
font-src/       字圖骨架資料（取自 hunter-moji）與其授權聲明
scripts/        字圖與字型的產生、測試腳本
core/, main.py  舊版 Python 工具
```

## 重新產生字圖與字型

一般開發與建置直接使用已提交的 `src/glyphVectors.ts` 和 `font/` 字型檔，不需要 Python。只有要修改字形或重建字型時，才需要 Python 3.12 以上與 Node.js。

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-font.txt

# 1. 由 font-src/hunter-moji-skeletons.json 重建 src/glyphVectors.ts（只有改骨架或線寬時需要）
.venv\Scripts\python.exe scripts/generate_clean_glyph_vectors.py

# 2. 由 src/glyphVectors.ts 產生 font/ 裡的 TTF、WOFF2 與組字規則
.venv\Scripts\python.exe scripts/build_hunter_font.py

# 3. 用 HarfBuzz 排版字型，逐一比對和網頁轉換器的結果是否相同（橫排與直排）
.venv\Scripts\python.exe scripts/test_hunter_font.py
```

改完字圖後請再執行 `pnpm test` 與 `pnpm build`。

## 舊版 Python 工具

專案最早是 Python 版本，字圖來自整理成 PNG 的素材（`text_img/text_img.zip`）。網頁版已改用 hunter-moji 骨架重畫的向量字圖，舊工具保留供參考。

![Hunter x Hunter](data/HunterxHunter.png)

![Text Converter](data/TextConverter.png)

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m zipfile -e text_img/text_img.zip text_img
.venv\Scripts\python.exe -m unittest discover -s tests -p "test_python_tools.py" -v
.venv\Scripts\python.exe main.py
```

- 在 `main.py` 設定要轉換的音節（例如 `['ha', 'n', '-', 'ta']`）、方向（`horizontal` 或 `vertical`）與 `padding`（字間重疊，建議不超過 35）。
- 輸出是透明背景、黑色獵人文字的圖片，可用 PIL 儲存。
- 橫寫時濁音、半濁音記號在右下角，直寫時在左下角；促音和拗音照日文用小字。

> `scripts/generate_glyph_vectors.py` 是舊版從 PNG 素材描出向量的工具，執行後會用舊字圖**覆寫** `src/glyphVectors.ts`。要維持目前的字形，請改用 `scripts/generate_clean_glyph_vectors.py`。

## 致謝與授權

### 字圖來源：hunter-moji

網頁轉換器與 Hunter Moji 字型的字圖，以 [hiraharu2001/hunter-moji](https://github.com/hiraharu2001/hunter-moji) 的字形中心線骨架為基礎，再由 `scripts/generate_clean_glyph_vectors.py` 統一描成圓頭圓角筆畫。骨架資料收在 [`font-src/hunter-moji-skeletons.json`](font-src/hunter-moji-skeletons.json)。hunter-moji 的字形是依日本電視台官方網站用語解說中的獵人文字表繪製。

hunter-moji 以 MIT 授權釋出。依授權要求，本專案保留其著作權與授權聲明，全文見 [`font-src/LICENSE-hunter-moji`](font-src/LICENSE-hunter-moji)；字型檔的版權欄位也註明了這個來源。

```text
MIT License

Copyright (c) 2026 hiraharu2001
```

### 獵人文字本身

獵人文字的原始設計屬於《HUNTER×HUNTER》原作者冨樫義博與相關權利人。本專案是同人性質的工具，產生的圖片與字型建議僅作個人、非商業使用。
