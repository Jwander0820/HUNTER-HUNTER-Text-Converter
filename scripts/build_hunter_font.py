"""產生獵人文字字型（TTF / WOFF2）。

字圖與對應規則全部取自網頁轉換器：
- scripts/export_font_data.mjs 匯出 src/glyphs.ts 的 glyphMap、romajiTokens
  與 src/glyphVectors.ts 的向量路徑。
- 字圖尺寸與濁音記號位置從 src/converter.ts 讀取；預設字距重疊 25 與網頁轉換器相同（--crop 可改）。

輸出：font/HunterMoji-Regular.ttf、font/HunterMoji-Regular.woff2、
font/hunter-moji-map.json（試用頁與測試使用）。

需要 Python 套件：fonttools、skia-pathops、brotli。
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import unicodedata
from pathlib import Path

import pathops
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.reverseContourPen import ReverseContourPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.svgLib.path import parse_path

ROOT = Path(__file__).resolve().parents[1]

FAMILY = "Hunter Moji"
PS_NAME = "HunterMoji-Regular"
VERSION = "0.2"

# 一個字圖的 1 像素 = 10 個字型單位，160 px 字圖 = 1600 units（1 em）。
UNITS_PER_PX = 10

MARK_NAMES = {"0_ex_zm.png": "zm", "0_ex_hzm.png": "hzm"}

# 轉換器沒有支援、但字型額外提供的羅馬拼音。只加在轉換器會判定為無法解析的
# 拼法上，不會改變任何轉換器能正確轉換的輸入（測試會檢查）。
EXTRA_ROMAJI: dict[str, list[str]] = {}
for head, base in {
    "ky": "ki", "gy": "gi", "sh": "shi", "sy": "shi", "j": "ji", "jy": "ji", "zy": "ji",
    "ch": "chi", "ty": "chi", "cy": "chi", "dy": "di", "hy": "hi", "by": "bi",
    "py": "pi", "my": "mi", "ry": "ri",
}.items():
    for vowel in ("a", "u", "o"):
        EXTRA_ROMAJI[head + vowel] = [base, "ly" + vowel]
for token, parts in {
    "she": ["shi", "le"], "je": ["ji", "le"], "che": ["chi", "le"],
    "fa": ["fu", "la"], "fi": ["fu", "li"], "fe": ["fu", "le"], "fo": ["fu", "lo"],
    "tsa": ["tsu", "la"], "tse": ["tsu", "le"], "tso": ["tsu", "lo"],
    "wi": ["u", "li"], "we": ["u", "le"],
    "va": ["vu", "la"], "vi": ["vu", "li"], "ve": ["vu", "le"], "vo": ["vu", "lo"],
}.items():
    EXTRA_ROMAJI[token] = parts
# ゔ：う + 濁音記號
EXTRA_SINGLE = {"vu": ["1_u.png", "0_ex_zm.png"]}

# 促音：重複子音（kka → っか）。n 不處理，維持轉換器 nna → ん な 的行為。
SOKUON_CONSONANTS = "bcdfghjkmprstvwyz"


def read_converter_constants(default_crop: int) -> dict:
    converter = (ROOT / "src" / "converter.ts").read_text(encoding="utf-8")

    def number(pattern: str, text: str) -> int:
        match = re.search(pattern, text)
        if not match:
            raise SystemExit(f"找不到常數：{pattern}")
        return int(match.group(1))

    def point(name: str) -> tuple[int, int]:
        match = re.search(rf"const {name} = \{{ x: (-?\d+), y: (-?\d+) \}}", converter)
        if not match:
            raise SystemExit(f"找不到常數：{name}")
        return int(match.group(1)), int(match.group(2))

    return {
        "glyphSize": number(r"const glyphSize = (\d+);", converter),
        "markSize": number(r"const markSize = (\d+);", converter),
        "markHorizontal": point("markHorizontal"),
        "markVertical": point("markVertical"),
        "defaultCrop": default_crop,
    }


def load_converter_data() -> dict:
    output = subprocess.run(
        ["node", str(ROOT / "scripts" / "export_font_data.mjs")],
        check=True, capture_output=True, text=True, encoding="utf-8",
    ).stdout
    return json.loads(output)


def glyph_name_for_file(filename: str) -> str:
    stem = filename.removesuffix(".png").split("_", 1)[1]
    return "hx_" + stem


class Builder:
    def __init__(self, data: dict, constants: dict):
        self.data = data
        self.vectors = data["glyphVectors"]
        self.c = constants
        self.size = constants["glyphSize"]
        self.upm = self.size * UNITS_PER_PX
        self.shift = constants["defaultCrop"] * UNITS_PER_PX
        self.advance = self.upm - 2 * self.shift
        self.ascender = round(self.upm * 0.88)
        self.descender = self.ascender - self.upm
        self.vertical_origin = self.ascender - self.shift

        self.glyphs: dict[str, object] = {}
        self.advances: dict[str, int] = {}
        self.cmap: dict[int, str] = {}
        # glyph 名稱 → 轉換器的 layer，用於測試與試用頁比對。
        self.glyph_layers: dict[str, list[str]] = {}

    # ---------- 輪廓 ----------
    def vector_path(self, filename: str, x: float, y: float, size: float) -> pathops.Path:
        vector = self.vectors[filename]
        path = pathops.Path(fillType=pathops.FillType.EVEN_ODD)
        sx = size / vector["width"] * UNITS_PER_PX
        sy = size / vector["height"] * UNITS_PER_PX
        transform = (sx, 0, 0, -sy, x * UNITS_PER_PX - self.shift, self.ascender - y * UNITS_PER_PX)
        parse_path(vector["path"], TransformPen(path.getPen(), transform))
        path.simplify(fix_winding=True)
        return path

    def layer_path(self, layer: list[str], direction: str = "horizontal", origin_x: float = 0) -> pathops.Path:
        path = self.vector_path(layer[0], origin_x, 0, self.size)
        if len(layer) > 1:
            mx, my = self.c["markHorizontal" if direction == "horizontal" else "markVertical"]
            mark = self.vector_path(layer[1], origin_x + mx, my, self.c["markSize"])
            path = pathops.op(path, mark, pathops.PathOp.UNION, fix_winding=True)
        return path

    def add_glyph(self, name: str, path: pathops.Path | None, advance: int, layer: list[str] | None = None) -> None:
        if name in self.glyphs:
            return
        ttpen = TTGlyphPen(None)
        if path is not None:
            recording = RecordingPen()
            path.draw(Cu2QuPen(recording, max_err=0.5, reverse_direction=False))
            area = AreaPen()
            recording.replay(area)
            # TrueType 外輪廓需為順時針（AreaPen 面積為負）。
            recording.replay(ReverseContourPen(ttpen) if area.value > 0 else ttpen)
        self.glyphs[name] = ttpen.glyph()
        self.advances[name] = advance
        if layer is not None:
            self.glyph_layers[name] = layer

    def glyph_for_layer(self, layer: list[str]) -> str:
        base = glyph_name_for_file(layer[0])
        if len(layer) == 1:
            name = base
        else:
            name = f"{base}.{MARK_NAMES[layer[1]]}"
        if name not in self.glyphs:
            self.add_glyph(name, self.layer_path(layer), self.advance, layer)
        return name

    # ---------- 組字 ----------
    def build(self) -> None:
        glyph_map: dict[str, list[str]] = self.data["glyphMap"]
        tokens: list[str] = self.data["romajiTokens"]

        notdef = pathops.Path(fillType=pathops.FillType.EVEN_ODD); p = notdef.getPen()
        for x0, y0, x1, y1 in ((100, -100, 900, 1300), (180, -20, 820, 1220)):
            p.moveTo((x0, y0)); p.lineTo((x1, y0)); p.lineTo((x1, y1)); p.lineTo((x0, y1)); p.closePath()
        notdef.simplify(fix_winding=True)
        self.add_glyph(".notdef", notdef, 1000)
        # 半形空白：寬度 0，與轉換器把空白當成分隔、不留空隙的行為一致。
        self.add_glyph("space", None, 0)
        # 全形空白：留一個字的空隙。
        self.add_glyph("uni3000", None, self.advance)
        self.cmap[0x20] = "space"
        self.cmap[0x3000] = "uni3000"

        # 所有字圖（含單獨使用的記號，例如羅馬拼音 zm 會畫成放大的圓）。
        bases = sorted(self.vectors)
        for filename in bases:
            self.glyph_for_layer([filename])

        kana_bases = [f for f in bases if f not in MARK_NAMES and f not in ("0_ex_lm.png", "10_dot.png")]
        for filename in kana_bases:
            for mark in MARK_NAMES:
                self.glyph_for_layer([filename, mark])

        # 直排：濁音記號改放在轉換器直排時的位置。
        self.vert_pairs: list[tuple[str, str]] = []
        for filename in kana_bases:
            for mark, short in MARK_NAMES.items():
                name = f"{glyph_name_for_file(filename)}.{short}"
                vname = name + ".vert"
                self.add_glyph(vname, self.layer_path([filename, mark], "vertical"), self.advance, [filename, mark])
                self.vert_pairs.append((name, vname))

        # 單獨出現的結合用濁音/半濁音記號：寬度 0，畫在前一個字的記號位置。
        mx, my = self.c["markHorizontal"]
        for mark, short in MARK_NAMES.items():
            path = self.vector_path(mark, mx - (self.advance / UNITS_PER_PX), my, self.c["markSize"])
            self.add_glyph(f"{short}.comb", path, 0)

        # 羅馬字輸入：小寫字母的佔位字形（虛線小方框），組成音節後會被替換。
        placeholder = pathops.Path(fillType=pathops.FillType.EVEN_ODD)
        p = placeholder.getPen()
        for x0, y0, x1, y1 in ((350, 250, 750, 650), (390, 290, 710, 610)):
            p.moveTo((x0, y0)); p.lineTo((x1, y0)); p.lineTo((x1, y1)); p.lineTo((x0, y1)); p.closePath()
        placeholder.simplify(fix_winding=True)
        for letter in "abcdefghijklmnopqrstuvwxyz":
            self.add_glyph(f"lat_{letter}", placeholder, self.advance)
            self.cmap[ord(letter)] = f"lat_{letter}"
            self.cmap[ord(letter.upper())] = f"lat_{letter}"
            self.cmap[0xFF41 + ord(letter) - 97] = f"lat_{letter}"
            self.cmap[0xFF21 + ord(letter) - 97] = f"lat_{letter}"

        # ---------- cmap：直接對應的字元 ----------
        for key, layer in glyph_map.items():
            if len(key) == 1 and not key.isascii():
                self.cmap[ord(key)] = self.glyph_for_layer(layer)
            elif len(key) == 1 and not key.isalpha():
                self.cmap[ord(key)] = self.glyph_for_layer(layer)

        # 全形 ASCII 符號、半形片假名等：依 NFKC 對應到轉換器的同一個字。
        for cp in list(range(0x3041, 0x3100)) + list(range(0xFF01, 0xFF5F)) + list(range(0xFF61, 0xFFA0)):
            if cp in self.cmap:
                continue
            char = chr(cp)
            normalized = unicodedata.normalize("NFKC", char).lower()
            if normalized in glyph_map and len(normalized) == 1 and not normalized.isalpha() or (
                normalized in glyph_map and not normalized.isascii()
            ):
                self.cmap[cp] = self.glyph_for_layer(glyph_map[normalized])
                continue
            decomposed = unicodedata.normalize("NFD", char)
            if len(decomposed) == 2 and decomposed[1] in "゙゚" and decomposed[0] in glyph_map:
                base_layer = glyph_map[decomposed[0]]
                if len(base_layer) == 1 and base_layer[0] in kana_bases:
                    mark = "0_ex_zm.png" if decomposed[1] == "゙" else "0_ex_hzm.png"
                    self.cmap[cp] = self.glyph_for_layer([base_layer[0], mark])
        for cp in (0x3099, 0x309B, 0xFF9E):
            self.cmap[cp] = "zm.comb"
        for cp in (0x309A, 0x309C, 0xFF9F):
            self.cmap[cp] = "hzm.comb"
        self.cmap.setdefault(0x301C, self.glyph_for_layer(["0_ex_lm.png"]))  # 〜

        # ---------- GSUB ----------
        lat = lambda s: " ".join(f"lat_{ch}" for ch in s)
        ligatures: list[str] = []
        singles: list[str] = []
        produced: dict[str, str] = {}  # 羅馬拼音 → 連字產生的字形
        for token in tokens:
            layer = glyph_map[token]
            if not token.isalpha():
                continue
            target = self.glyph_for_layer(layer)
            if len(token) == 1:
                singles.append(f"    sub lat_{token} by {target};")
            else:
                ligatures.append(f"    sub {lat(token)} by {target};")
                produced[token] = target

        for token, layer in EXTRA_SINGLE.items():
            if token not in glyph_map:
                ligatures.append(f"    sub {lat(token)} by {self.glyph_for_layer(layer)};")
                produced[token] = self.glyph_for_layer(layer)
                self.extra_tokens = getattr(self, "extra_tokens", {})
                self.extra_tokens[token] = [layer]

        splits: list[str] = []
        self.extra_tokens = getattr(self, "extra_tokens", {})
        for token, parts in EXTRA_ROMAJI.items():
            if token in glyph_map:
                raise SystemExit(f"額外拼音與轉換器重複：{token}")
            layers = [EXTRA_SINGLE.get(part) or glyph_map[part] for part in parts]
            temp = f"lig_{token}"
            self.add_glyph(temp, None, 0)
            ligatures.append(f"    sub {lat(token)} by {temp};")
            produced[token] = temp
            splits.append(f"    sub {temp} by {' '.join(self.glyph_for_layer(l) for l in layers)};")
            self.extra_tokens[token] = layers

        small_tsu = self.glyph_for_layer(glyph_map["っ"])
        # 在羅馬拼音連字之後執行：只有沒被組成音節、後面又接同子音音節的字母才變成っ，
        # 例如 kka → k + か → っか；dotta 的 t 已被 dot 用掉，不受影響。
        sokuon = []
        for c in SOKUON_CONSONANTS:
            heads = (c, "ch") if c == "t" else (c,)
            targets = sorted({g for t, g in produced.items() if t.startswith(heads)})
            if targets:
                sokuon.append(f"    sub lat_{c}' [{' '.join(targets)}] by {small_tsu};")

        compose: list[str] = []
        for filename in kana_bases:
            base = glyph_name_for_file(filename)
            for mark, short in MARK_NAMES.items():
                compose.append(f"    sub {base} {short}.comb by {base}.{short};")

        vertical = [f"    sub {a} by {b};" for a, b in self.vert_pairs]

        nl = "\n"
        self.fea = f"""
languagesystem DFLT dflt;
languagesystem latn dflt;
languagesystem kana dflt;
languagesystem hani dflt;

lookup romaji {{
{nl.join(ligatures)}
}} romaji;

lookup sokuon {{
{nl.join(sokuon)}
}} sokuon;

lookup romaji_single {{
{nl.join(singles)}
}} romaji_single;

lookup romaji_split {{
{nl.join(splits)}
}} romaji_split;

lookup compose {{
{nl.join(compose)}
}} compose;

lookup vertical {{
{nl.join(vertical)}
}} vertical;

feature ccmp {{ lookup romaji; lookup sokuon; lookup romaji_single; lookup romaji_split; lookup compose; }} ccmp;
feature liga {{ lookup romaji; lookup sokuon; lookup romaji_single; lookup romaji_split; lookup compose; }} liga;
feature calt {{ lookup romaji; lookup sokuon; lookup romaji_single; lookup romaji_split; lookup compose; }} calt;
feature vert {{ lookup vertical; }} vert;
feature vrt2 {{ lookup vertical; }} vrt2;
"""

    # ---------- 輸出 ----------
    def save(self, out_dir: Path) -> dict:
        order = [".notdef"] + [n for n in self.glyphs if n != ".notdef"]
        fb = FontBuilder(self.upm, isTTF=True)
        fb.setupGlyphOrder(order)
        fb.setupCharacterMap(self.cmap)
        fb.setupGlyf({n: self.glyphs[n] for n in order})
        glyf = fb.font["glyf"]
        hmtx, vmtx = {}, {}
        for name in order:
            g = glyf[name]
            g.recalcBounds(glyf)
            has_ink = getattr(g, "numberOfContours", 0) != 0
            x_min = g.xMin if has_ink else 0
            y_max = g.yMax if has_ink else self.vertical_origin
            hmtx[name] = (self.advances[name], x_min)
            v_adv = self.advance if self.advances[name] else 0
            vmtx[name] = (v_adv, self.vertical_origin - y_max)
        fb.setupHorizontalMetrics(hmtx)
        fb.setupHorizontalHeader(ascent=self.ascender, descent=self.descender)
        fb.setupVerticalMetrics(vmtx)
        fb.setupVerticalHeader(ascent=self.upm // 2, descent=-(self.upm // 2))
        fb.setupNameTable({
            "copyright": "Fan-made font. Glyph skeletons from hunter-moji, Copyright (c) 2026 hiraharu2001, MIT License. The original character designs belong to their respective rights holders.",
            "familyName": FAMILY,
            "styleName": "Regular",
            "uniqueFontIdentifier": f"{PS_NAME};{VERSION}",
            "fullName": f"{FAMILY} Regular",
            "version": f"Version {VERSION}",
            "psName": PS_NAME,
            "description": "Kana and romaji to HUNTER x HUNTER style glyphs, generated from HUNTER-HUNTER-Text-Converter vectors.",
            "licenseDescription": "Glyph skeleton data: MIT License, Copyright (c) 2026 hiraharu2001 (https://github.com/hiraharu2001/hunter-moji). See font-src/LICENSE-hunter-moji.",
        })
        fb.setupOS2(
            sTypoAscender=self.ascender, sTypoDescender=self.descender, sTypoLineGap=0,
            usWinAscent=self.ascender, usWinDescent=-self.descender, fsType=0,
            achVendID="NONE", fsSelection=0x40 | 0x80, version=4,
        )
        fb.setupPost(keepGlyphNames=True)
        addOpenTypeFeaturesFromString(fb.font, self.fea)
        os2 = fb.font["OS/2"]
        os2.recalcUnicodeRanges(fb.font)
        os2.recalcCodePageRanges(fb.font)

        out_dir.mkdir(parents=True, exist_ok=True)
        ttf = out_dir / f"{PS_NAME}.ttf"
        fb.font.save(ttf)
        fb.font.flavor = "woff2"
        fb.font.save(out_dir / f"{PS_NAME}.woff2")
        (out_dir / "features.fea").write_text(self.fea, encoding="utf-8")

        info = {
            "family": FAMILY,
            "unitsPerEm": self.upm,
            "advance": self.advance,
            "ascender": self.ascender,
            "defaultCrop": self.c["defaultCrop"],
            "glyphLayers": self.glyph_layers,
            "extraRomaji": {k: v for k, v in self.extra_tokens.items()},
        }
        (out_dir / "hunter-moji-map.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
        return info


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=ROOT / "font")
    parser.add_argument("--crop", type=int, default=25, help="字距重疊，預設與網頁轉換器相同（25）")
    args = parser.parse_args()
    builder = Builder(load_converter_data(), read_converter_constants(args.crop))
    builder.build()
    builder.save(args.out)
    print(f"已產生 {len(builder.glyphs)} 個字形、{len(builder.cmap)} 個字元對應 → {args.out}")


if __name__ == "__main__":
    main()
