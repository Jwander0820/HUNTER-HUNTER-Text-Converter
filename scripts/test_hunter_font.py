"""比對字型排版結果與網頁轉換器 parseInput 是否一致。

用法：python scripts/test_hunter_font.py [字型資料夾]
需要 uharfbuzz 與 Node.js。
"""

from __future__ import annotations

import json
import random
import subprocess
import sys
from pathlib import Path

import uharfbuzz as hb

ROOT = Path(__file__).resolve().parents[1]
FONT_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "font"


def converter_parse(texts: list[str]) -> list[dict]:
    out = subprocess.run(
        ["node", str(ROOT / "scripts" / "parse_batch.mjs")],
        input=json.dumps(texts), check=True, capture_output=True, text=True, encoding="utf-8",
    ).stdout
    return json.loads(out)


def main() -> int:
    info = json.loads((FONT_DIR / "hunter-moji-map.json").read_text(encoding="utf-8"))
    layers_of = info["glyphLayers"]
    advance = info["advance"]
    blob = hb.Blob.from_file_path(str(FONT_DIR / "HunterMoji-Regular.ttf"))
    face = hb.Face(blob)
    font = hb.Font(face)

    def shape(text: str, direction: str) -> tuple[list[str], list[tuple[int, int]]]:
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        buf.direction = direction
        hb.shape(font, buf)
        names = [font.get_glyph_name(i.codepoint) for i in buf.glyph_infos]
        advs = [(p.x_advance, p.y_advance) for p in buf.glyph_positions]
        return names, advs

    data = json.loads(subprocess.run(
        ["node", str(ROOT / "scripts" / "export_font_data.mjs")], check=True, capture_output=True,
        text=True, encoding="utf-8").stdout)
    keys = list(data["glyphMap"])
    tokens = data["romajiTokens"]
    rng = random.Random(870)
    texts = set(keys)
    texts.update(["ハンターハンター", "はんたーはんたー", "ha n - ta ha n - ta", "テキストコンバータ",
                  "かわいいね-", "pa pi pu pe po", "kaあ", "ﾊﾟﾋﾟﾌﾟﾍﾟﾎﾟ", "が", "ＨＡ Ｎ", "ぎゃく", "きって",
                  "konnichiha", "kanna", "nna", "zm hzm lm dot", "ゴン フリークス", "キルア ゾルディック"])
    kana = [k for k in keys if not k.isascii()]
    for _ in range(400):
        texts.add("".join(rng.choice(kana) for _ in range(rng.randint(1, 8))))
        texts.add("".join(rng.choice(tokens) for _ in range(rng.randint(1, 6))))
        texts.add(" ".join(rng.choice(tokens + kana) for _ in range(rng.randint(1, 6))))
        texts.add("".join(rng.choice("abcdefghijklmnopqrstuvwxyz-.~ ") for _ in range(rng.randint(1, 8))))
    texts = sorted(texts)
    parsed = converter_parse(texts)

    checked = failures = 0
    for text, result in zip(texts, parsed):
        if "error" in result or result["invalid"]:
            continue  # 轉換器無法完整解析的輸入，字型可以有自己的處理方式。
        expected = result["layers"]
        for direction in ("ltr", "ttb"):
            names, advs = shape(text, direction)
            got, bad_adv = [], False
            for name, (xa, ya) in zip(names, advs):
                if name == "space":
                    if (xa, ya) != (0, 0):
                        bad_adv = True
                    continue
                got.append(layers_of.get(name, [f"?{name}"]))
                expect_adv = (advance, 0) if direction == "ltr" else (0, -advance)
                if (xa, ya) != expect_adv:
                    bad_adv = True
            checked += 1
            if got != expected or bad_adv:
                failures += 1
                if failures <= 20:
                    print(f"不一致 [{direction}] {text!r}\n  轉換器: {expected}\n  字型:   {got} {names} {advs}")

    # 直排時濁音字必須換成直排字形。
    names, _ = shape("がぱ", "ttb")
    if not all(n.endswith(".vert") for n in names):
        failures += 1
        print("直排濁音字沒有換成直排字形：", names)

    # 字型額外支援的拼法。
    extra = {"きゃく": "kyaku", "しゃしん": "shashin", "きって": "kitte", "まっちゃ": "matcha", "ゔぁ": "va",
             "ぢゃ": "dya", "ふぁ": "fa"}
    for kana_text, romaji in extra.items():
        a, _ = shape(kana_text, "ltr")
        b, _ = shape(romaji, "ltr")
        if a != b:
            failures += 1
            print(f"額外拼音不一致：{kana_text} {a} vs {romaji} {b}")

    print(f"比對 {checked} 組（橫排與直排），不一致 {failures} 組")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
