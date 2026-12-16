import { downloadCanvas, MAX_INPUT_LENGTH, parseInput, renderGlyphs } from "./converter.ts";
import type { Direction, ParsedInput } from "./converter.ts";
import { glyphMap } from "./glyphs.ts";
import type { GlyphLayer } from "./glyphs.ts";
import { glyphSvg, maxGlyphsFor } from "./glyphSvg.ts";
import { kanaSets } from "./kanaKeys.ts";
import "./styles.css";

type AppState = {
  direction: Direction;
  crop: number;
  input: string;
  grid: boolean;
  kanaSet: string;
};

type Tone = "neutral" | "success" | "warning";

const examples = ["ha n - ta ha n - ta", "テキストコンバータ", "かわいいね-", "pa pi pu pe po"];
const repositoryUrl = "https://github.com/Jwander0820/HUNTER-HUNTER-Text-Converter";
const decorative = 'aria-hidden="true" focusable="false"';

const state: AppState = {
  direction: "horizontal",
  crop: 25,
  input: "ha n - ta ha n - ta",
  grid: false,
  kanaSet: kanaSets[0].id,
};
let lastParsedText: string | undefined;
let parsed: ParsedInput = { layers: [], labels: [], invalid: [] };

const app = document.querySelector<HTMLDivElement>("#app");

if (!app) {
  throw new Error("App root was not found.");
}

const hunter: GlyphLayer[] = ["ha", "n", "ta", "-"].map((key) => glyphMap[key]);
const wordmarkHalf = glyphSvg(hunter, { crop: 30, inset: 18, attributes: decorative });
const canCopyImage = typeof ClipboardItem !== "undefined" && Boolean(navigator.clipboard?.write);

app.innerHTML = `
  <div class="page">
    <header class="masthead">
      <p class="wordmark" role="img" aria-label="ハンター×ハンター">
        ${wordmarkHalf}<span class="wordmark-cross" aria-hidden="true">×</span>${wordmarkHalf}
      </p>
      <div class="masthead-copy">
        <h1>獵人文字產生器</h1>
        <p>輸入日文假名或羅馬拼音，轉成《HUNTER×HUNTER》裡的獵人文字，下載成透明背景的 PNG。</p>
      </div>
    </header>

    <main class="desk">
      <section class="console" aria-label="文字設定">
        <div class="field-head">
          <label class="field-label" for="source-text">輸入文字</label>
          <button id="clear-button" class="quiet-button" type="button">清空</button>
        </div>
        <textarea
          id="source-text"
          class="source-input"
          autocomplete="off"
          autocapitalize="off"
          spellcheck="false"
          rows="3"
          maxlength="${MAX_INPUT_LENGTH}"
          aria-describedby="input-help capacity"
          placeholder="ハンター 或 ha n - ta"
        ></textarea>

        <div id="capacity" class="capacity">
          <span id="char-count"></span>
          <span class="capacity-glyphs">
            <span id="glyph-count"></span>
            <span class="capacity-track" aria-hidden="true"><span id="glyph-meter"></span></span>
          </span>
        </div>
        <p id="input-help" class="helper">假名可以連續輸入；羅馬拼音請用空格分開音節，例如 ha n ta。長音用 - 或 ー。</p>

        <div class="examples" role="group" aria-label="試用範例">
          ${examples.map((example) => `<button class="example" type="button" data-example="${example}">${example}</button>`).join("")}
        </div>

        <div class="spacing">
          <div class="field-head">
            <label class="field-label" for="crop-range">字距</label>
            <output id="crop-value" for="crop-range"></output>
          </div>
          <input id="crop-range" class="range" type="range" min="0" max="48" step="1" aria-describedby="crop-hint" />
          <div id="crop-hint" class="range-hints"><span>寬鬆</span><span>緊密</span></div>
        </div>

        <details class="kana-pad">
          <summary><span class="kana-pad-title">假名鍵盤</span><span class="kana-pad-note">沒有日文輸入法時，點一下就插入到游標位置</span></summary>
          <div class="kana-tabs" role="tablist" aria-label="假名分類">
            ${kanaSets
              .map(
                (set) =>
                  `<button class="kana-tab" type="button" role="tab" id="tab-${set.id}" aria-controls="panel-${set.id}" data-kana-set="${set.id}">${set.label}</button>`,
              )
              .join("")}
          </div>
          ${kanaSets
            .map(
              (set) => `
            <div class="kana-grid" role="tabpanel" id="panel-${set.id}" aria-labelledby="tab-${set.id}" data-kana-panel="${set.id}">
              ${set.rows
                .flat()
                .map((kana) =>
                  kana
                    ? `<button class="kana-key" type="button" data-kana="${kana}" aria-label="插入 ${kana === "." ? "點" : kana}">${glyphSvg([glyphMap[kana]], { inset: 14, attributes: decorative })}<span>${kana}</span></button>`
                    : `<span class="kana-gap" aria-hidden="true"></span>`,
                )
                .join("")}
            </div>`,
            )
            .join("")}
          <div class="kana-actions">
            <button id="kana-backspace" class="quiet-button" type="button">刪除前一字</button>
          </div>
        </details>
      </section>

      <section class="stage" aria-label="輸出預覽">
        <div class="stage-bar">
          <div class="segmented" role="group" aria-label="排列方向">
            <button class="segment" type="button" data-direction="horizontal">橫排</button>
            <button class="segment" type="button" data-direction="vertical">直排</button>
          </div>
          <button id="grid-button" class="toggle" type="button" aria-pressed="false">透明格線</button>
          <span id="image-size" class="image-size"></span>
        </div>

        <div class="paper">
          <canvas id="preview-canvas" aria-label="獵人文字圖片預覽"></canvas>
          <p id="empty-state" class="empty-state"></p>
        </div>

        <div class="decoder-wrap">
          <ol id="decoder" class="decoder" aria-label="逐字對照"></ol>
        </div>

        <div class="export">
          <p id="status-text" class="status" role="status"></p>
          <div class="export-actions">
            ${canCopyImage ? `<button id="copy-button" class="secondary-button" type="button">複製圖片</button>` : ""}
            <button id="download-button" class="primary-button" type="button">
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5"/></svg>
              下載 PNG
            </button>
          </div>
        </div>
      </section>
    </main>

    <footer class="colophon">
      <p>轉換全程在你的瀏覽器裡完成，文字和圖片都不會上傳。</p>
      <a href="${repositoryUrl}" target="_blank" rel="noopener">GitHub 原始碼</a>
    </footer>
  </div>
`;

const input = requireElement<HTMLTextAreaElement>("#source-text");
const cropRange = requireElement<HTMLInputElement>("#crop-range");
const cropValue = requireElement<HTMLOutputElement>("#crop-value");
const charCount = requireElement<HTMLSpanElement>("#char-count");
const glyphCount = requireElement<HTMLSpanElement>("#glyph-count");
const glyphMeter = requireElement<HTMLSpanElement>("#glyph-meter");
const capacity = requireElement<HTMLDivElement>("#capacity");
const statusText = requireElement<HTMLParagraphElement>("#status-text");
const decoder = requireElement<HTMLOListElement>("#decoder");
const decoderWrap = requireElement<HTMLDivElement>(".decoder-wrap");
const canvas = requireElement<HTMLCanvasElement>("#preview-canvas");
const emptyState = requireElement<HTMLParagraphElement>("#empty-state");
const downloadButton = requireElement<HTMLButtonElement>("#download-button");
const copyButton = document.querySelector<HTMLButtonElement>("#copy-button");
const directionButtons = Array.from(document.querySelectorAll<HTMLButtonElement>("[data-direction]"));
const exampleButtons = Array.from(document.querySelectorAll<HTMLButtonElement>("[data-example]"));
const kanaTabs = Array.from(document.querySelectorAll<HTMLButtonElement>("[data-kana-set]"));
const kanaPanels = Array.from(document.querySelectorAll<HTMLDivElement>("[data-kana-panel]"));
const clearButton = requireElement<HTMLButtonElement>("#clear-button");
const gridButton = requireElement<HTMLButtonElement>("#grid-button");
const backspaceButton = requireElement<HTMLButtonElement>("#kana-backspace");
const imageSize = requireElement<HTMLSpanElement>("#image-size");
const paper = requireElement<HTMLDivElement>(".paper");

input.value = state.input;
cropRange.value = String(state.crop);

input.addEventListener("input", () => setInput(input.value));

clearButton.addEventListener("click", () => {
  setInput("");
  input.focus();
});

cropRange.addEventListener("input", () => {
  state.crop = Number(cropRange.value);
  updatePreview();
});

directionButtons.forEach((button) => {
  button.addEventListener("click", () => {
    state.direction = button.dataset.direction as Direction;
    updatePreview();
  });
});

exampleButtons.forEach((button) => {
  button.addEventListener("click", () => {
    setInput(button.dataset.example ?? "");
    input.focus();
  });
});

gridButton.addEventListener("click", () => {
  state.grid = !state.grid;
  paper.classList.toggle("is-transparent", state.grid);
  gridButton.setAttribute("aria-pressed", String(state.grid));
});

kanaTabs.forEach((tab) => {
  tab.addEventListener("click", () => selectKanaSet(tab.dataset.kanaSet ?? kanaSets[0].id));
  tab.addEventListener("keydown", (event) => {
    if (event.key !== "ArrowRight" && event.key !== "ArrowLeft") {
      return;
    }
    const index = kanaTabs.indexOf(tab);
    const next = kanaTabs[(index + (event.key === "ArrowRight" ? 1 : -1) + kanaTabs.length) % kanaTabs.length];
    selectKanaSet(next.dataset.kanaSet ?? kanaSets[0].id);
    next.focus();
  });
});

document.querySelectorAll<HTMLButtonElement>("[data-kana]").forEach((key) => {
  key.addEventListener("click", () => insertAtCursor(key.dataset.kana ?? ""));
});

backspaceButton.addEventListener("click", () => {
  const start = input.selectionStart;
  const end = input.selectionEnd;
  if (start !== end) {
    input.setRangeText("", start, end, "end");
  } else if (start > 0) {
    // Remove a whole code point so surrogate pairs never split.
    const removed = Array.from(input.value.slice(0, start)).pop() ?? "";
    input.setRangeText("", start - removed.length, start, "end");
  }
  setInput(input.value);
});

downloadButton.addEventListener("click", () => {
  if (downloadButton.disabled) {
    return;
  }

  try {
    downloadCanvas(canvas);
    setStatus("已下載 PNG", "success");
  } catch (error) {
    setStatus(error instanceof Error ? error.message : "PNG 下載失敗，請重試。", "warning");
    setExportEnabled(false);
  }
});

copyButton?.addEventListener("click", async () => {
  if (copyButton.disabled) {
    return;
  }
  try {
    const blob = await new Promise<Blob>((resolve, reject) => {
      canvas.toBlob((value) => (value ? resolve(value) : reject(new Error("PNG 產生失敗"))), "image/png");
    });
    await navigator.clipboard.write([new ClipboardItem({ "image/png": blob })]);
    setStatus("已複製圖片，可以直接貼到其他地方", "success");
  } catch {
    setStatus("瀏覽器沒有允許複製圖片，請改用下載 PNG。", "warning");
  }
});

selectKanaSet(state.kanaSet);
updatePreview();

function setInput(value: string): void {
  state.input = value;
  if (input.value !== value) {
    input.value = value;
  }
  updatePreview();
}

function insertAtCursor(text: string): void {
  const start = input.selectionStart;
  const end = input.selectionEnd;
  if (input.value.length - (end - start) + text.length > MAX_INPUT_LENGTH) {
    setStatus(`輸入已達 ${MAX_INPUT_LENGTH.toLocaleString()} 個字元上限。`, "warning");
    return;
  }
  input.setRangeText(text, start, end, "end");
  setInput(input.value);
}

function selectKanaSet(id: string): void {
  state.kanaSet = id;
  kanaTabs.forEach((tab) => {
    const selected = tab.dataset.kanaSet === id;
    tab.setAttribute("aria-selected", String(selected));
    tab.tabIndex = selected ? 0 : -1;
  });
  kanaPanels.forEach((panel) => {
    panel.hidden = panel.dataset.kanaPanel !== id;
  });
}

function updatePreview(): void {
  paper.classList.toggle("is-vertical", state.direction === "vertical");
  cropValue.value = String(state.crop);
  directionButtons.forEach((button) => {
    button.setAttribute("aria-pressed", String(button.dataset.direction === state.direction));
  });
  clearButton.disabled = state.input.length === 0;
  exampleButtons.forEach((button) => button.setAttribute("aria-pressed", String(button.dataset.example === state.input)));
  charCount.textContent = `${state.input.length.toLocaleString()} / ${MAX_INPUT_LENGTH.toLocaleString()} 字元`;

  const limit = maxGlyphsFor(state.direction, state.crop);
  setExportEnabled(false);

  try {
    // Changing spacing or direction can reuse parsing and the decoder strip.
    if (lastParsedText !== state.input) {
      parsed = parseInput(state.input);
      lastParsedText = state.input;
      renderDecoder(parsed);
    }
    updateCapacity(parsed.layers.length, limit);

    const hasGlyphs = parsed.layers.length > 0;
    emptyState.hidden = hasGlyphs;
    canvas.hidden = !hasGlyphs;

    if (!hasGlyphs) {
      const unsupported = parsed.invalid.length > 0;
      emptyState.textContent = unsupported ? "沒有可以轉換的音節" : "輸入假名或羅馬拼音，這裡會即時出現獵人文字";
      setStatus(unsupported ? `無法辨識：${parsed.invalid.join("、")}。請輸入日文假名或羅馬拼音。` : "", unsupported ? "warning" : "neutral");
      imageSize.textContent = "";
      clearCanvas();
      return;
    }

    renderGlyphs(parsed.layers, state.direction, state.crop, canvas);
    imageSize.textContent = `${canvas.width} × ${canvas.height} px`;
    setStatus(
      parsed.invalid.length ? `已略過無法辨識的字元：${parsed.invalid.join("、")}` : `${parsed.layers.length} 個字圖，可以下載了`,
      parsed.invalid.length ? "warning" : "success",
    );
    setExportEnabled(true);
  } catch (error) {
    const message = error instanceof Error ? error.message : "預覽產生失敗";
    const parseFailed = lastParsedText !== state.input;
    lastParsedText = undefined;
    decoder.replaceChildren();
    decoderWrap.hidden = true;
    updateCapacity(parseFailed ? undefined : parsed.layers.length, limit);
    setStatus(message, "warning");
    canvas.hidden = true;
    emptyState.hidden = false;
    emptyState.textContent = message;
    imageSize.textContent = "";
    clearCanvas();
  }
}

/** `count` is undefined when the input was too long to parse at all. */
function updateCapacity(count: number | undefined, limit: number): void {
  const ratio = count === undefined || !limit ? Infinity : count / limit;
  glyphCount.textContent = count === undefined ? `超過 ${limit} 字圖上限` : `${count} / ${limit} 字圖`;
  glyphMeter.style.width = `${Math.min(100, ratio * 100)}%`;
  capacity.dataset.state = ratio > 1 ? "over" : ratio >= 0.8 ? "near" : "ok";
}

function renderDecoder(result: ParsedInput): void {
  decoder.innerHTML = result.layers
    .map(
      (layer, index) =>
        `<li>${glyphSvg([layer], { inset: 14, attributes: decorative })}<span>${escapeHtml(result.labels[index])}</span></li>`,
    )
    .join("");
  decoderWrap.hidden = result.layers.length === 0;
}

function setStatus(message: string, tone: Tone): void {
  statusText.textContent = message;
  statusText.dataset.tone = tone;
}

function setExportEnabled(enabled: boolean): void {
  downloadButton.disabled = !enabled;
  if (copyButton) {
    copyButton.disabled = !enabled;
  }
}

function clearCanvas(): void {
  // Release the old bitmap and prevent stale output after invalid/oversized input.
  canvas.width = 1;
  canvas.height = 1;
}

function requireElement<T extends Element>(selector: string): T {
  const element = document.querySelector<T>(selector);
  if (!element) {
    throw new Error(`Missing UI element: ${selector}`);
  }

  return element;
}

function escapeHtml(value: string): string {
  return value
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}
