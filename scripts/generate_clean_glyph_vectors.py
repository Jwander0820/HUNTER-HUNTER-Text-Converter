"""用乾淨的幾何筆畫重建 src/glyphVectors.ts。

舊版 glyphVectors.ts 是從截圖描出來的填色外框，線寬和邊緣不太一致。
這支腳本改用 font-src/hunter-moji-skeletons.json 裡的中心線骨架
（取自 hiraharu2001/hunter-moji，MIT 授權，見 font-src/LICENSE-hunter-moji），
統一用圓頭圓角的筆畫粗細描成外框，再寫回同樣的檔名鍵與尺寸，
轉換器與字型產生器都不用改。

用法：
    python scripts/generate_clean_glyph_vectors.py
    python scripts/generate_clean_glyph_vectors.py --stroke 9 --out src/glyphVectors.ts

需要：skia-pathops、fonttools（見 requirements-font.txt）。
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pathops
from fontTools.pens.basePen import BasePen
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path

ROOT = Path(__file__).resolve().parents[1]
SKELETONS = ROOT / "font-src" / "hunter-moji-skeletons.json"
OUTPUT_FILE = ROOT / "src" / "glyphVectors.ts"

GLYPH_SIZE = 160
MARK_SIZE = 30

# 骨架座標（100 格）放進 160 格字框的方式：骨架中心 (45, 48) 對到字框中心 (80, 80)。
SKELETON_CENTER = (45.0, 48.0)
BODY_CENTER = (80.0, 80.0)
# 小寫假名（ぁ、っ、ゃ…）縮小後放在字框下半，中心 (80, 100)，與舊字圖位置相同。
SMALL_CENTER = (80.0, 100.0)

# 檔名（去掉行號與 .png）對應的假名
ROMAJI_TO_KANA = {
    "a": "あ", "i": "い", "u": "う", "e": "え", "o": "お",
    "ka": "か", "ki": "き", "ku": "く", "ke": "け", "ko": "こ",
    "sa": "さ", "shi": "し", "su": "す", "se": "せ", "so": "そ",
    "ta": "た", "chi": "ち", "tsu": "つ", "te": "て", "to": "と",
    "na": "な", "ni": "に", "nu": "ぬ", "ne": "ね", "no": "の",
    "ha": "は", "hi": "ひ", "fu": "ふ", "he": "へ", "ho": "ほ",
    "ma": "ま", "mi": "み", "mu": "む", "me": "め", "mo": "も",
    "ya": "や", "yu": "ゆ", "yo": "よ",
    "ra": "ら", "ri": "り", "ru": "る", "re": "れ", "ro": "ろ",
    "wa": "わ", "wo": "を", "n": "ん", "ex_lm": "ー",
}

GLYPH_FILES = [
    "0_ex_lm", "0_n", "0_wa", "0_wo",
    "1_a", "1_e", "1_i", "1_o", "1_u",
    "1_small_a", "1_small_e", "1_small_i", "1_small_o", "1_small_u",
    "2_ka", "2_ke", "2_ki", "2_ko", "2_ku",
    "3_sa", "3_se", "3_shi", "3_so", "3_su",
    "4_chi", "4_small_tsu", "4_ta", "4_te", "4_to", "4_tsu",
    "5_na", "5_ne", "5_ni", "5_no", "5_nu",
    "6_fu", "6_ha", "6_he", "6_hi", "6_ho",
    "7_ma", "7_me", "7_mi", "7_mo", "7_mu",
    "8_small_ya", "8_small_yo", "8_small_yu", "8_ya", "8_yo", "8_yu",
    "9_ra", "9_re", "9_ri", "9_ro", "9_ru",
]


def stroke_outline(d: str, width: float, transform: tuple) -> pathops.Path:
    path = pathops.Path()
    parse_path(d, TransformPen(path.getPen(allow_open_paths=True), transform))
    path.stroke(width, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
    path.convertConicsToQuads()
    path.simplify(fix_winding=True)
    return path


def circle(cx: float, cy: float, r: float, clockwise: bool = False) -> pathops.Path:
    k = 0.5522847498 * r
    pts = [
        ((cx + r, cy + k), (cx + k, cy + r), (cx, cy + r)),
        ((cx - k, cy + r), (cx - r, cy + k), (cx - r, cy)),
        ((cx - r, cy - k), (cx - k, cy - r), (cx, cy - r)),
        ((cx + k, cy - r), (cx + r, cy - k), (cx + r, cy)),
    ]
    path = pathops.Path()
    pen = path.getPen()
    pen.moveTo((cx + r, cy))
    for seg in pts:
        pen.curveTo(*seg)
    pen.closePath()
    path.convertConicsToQuads()
    return path


def union(paths: list[pathops.Path]) -> pathops.Path:
    out = pathops.Path()
    for p in paths:
        out = pathops.op(out, p, pathops.PathOp.UNION, fix_winding=True)
    return out


def glyph_outline(skeleton: dict, small: bool, stroke: float, scale: float, small_scale: float, small_stroke: float) -> pathops.Path:
    s = scale * (small_scale if small else 1.0)
    cx, cy = SMALL_CENTER if small else BODY_CENTER
    sx, sy = SKELETON_CENTER
    transform = (s, 0, 0, s, cx - sx * s, cy - sy * s)
    width = stroke * scale * (small_stroke if small else 1.0)
    parts = [stroke_outline(d, width, transform) for d in skeleton.get("paths", [])]
    parts += [circle(cx + (dot["cx"] - sx) * s, cy + (dot["cy"] - sy) * s, dot["r"] * s) for dot in skeleton.get("dots", [])]
    return union(parts)


class SVGPen(BasePen):
    """輸出 M/L/Q/Z，座標取到小數兩位。"""

    def __init__(self):
        super().__init__(None)
        self.parts: list[str] = []

    @staticmethod
    def _f(v: float) -> str:
        text = f"{v:.2f}".rstrip("0").rstrip(".")
        return "0" if text in ("-0", "") else text

    def _pt(self, pt) -> str:
        return f"{self._f(pt[0])} {self._f(pt[1])}"

    def _moveTo(self, pt):
        self.parts.append("M" + self._pt(pt))

    def _lineTo(self, pt):
        self.parts.append("L" + self._pt(pt))

    def _qCurveToOne(self, p1, p2):
        self.parts.append("Q" + self._pt(p1) + " " + self._pt(p2))

    def _curveToOne(self, p1, p2, p3):
        self.parts.append("C" + self._pt(p1) + " " + self._pt(p2) + " " + self._pt(p3))

    def _closePath(self):
        self.parts.append("Z")

    def text(self) -> str:
        return "".join(self.parts)


def to_svg(path: pathops.Path) -> str:
    pen = SVGPen()
    path.draw(pen)
    return pen.text()


def build(stroke: float, scale: float, small_scale: float, small_stroke: float) -> dict[str, dict]:
    data = json.loads(SKELETONS.read_text(encoding="utf-8"))["glyphs"]
    vectors: dict[str, dict] = {}
    for name in GLYPH_FILES:
        key = name.split("_", 1)[1]
        small = key.startswith("small_")
        kana = ROMAJI_TO_KANA[key.removeprefix("small_")]
        outline = glyph_outline(data[kana], small, stroke, scale, small_scale, small_stroke)
        vectors[f"{name}.png"] = {"width": GLYPH_SIZE, "height": GLYPH_SIZE, "path": to_svg(outline)}

    # 濁音點、半濁音圈與「・」直接用同心圓畫，尺寸沿用舊字圖。
    vectors["0_ex_zm.png"] = {"width": MARK_SIZE, "height": MARK_SIZE, "path": to_svg(circle(15, 15, 11.5))}
    ring = pathops.op(circle(15, 15, 13.2), circle(15, 15, 5), pathops.PathOp.DIFFERENCE, fix_winding=True)
    vectors["0_ex_hzm.png"] = {"width": MARK_SIZE, "height": MARK_SIZE, "path": to_svg(ring)}
    vectors["10_dot.png"] = {"width": GLYPH_SIZE, "height": GLYPH_SIZE, "path": to_svg(circle(80, 80, 11.4))}
    return dict(sorted(vectors.items()))


def write_ts(vectors: dict[str, dict], out: Path) -> None:
    lines = [
        "// 由 scripts/generate_clean_glyph_vectors.py 產生，請勿手動修改。",
        "// 字形骨架取自 hiraharu2001/hunter-moji（MIT），授權見 font-src/LICENSE-hunter-moji。",
        "export type GlyphVector = {",
        "  width: number;",
        "  height: number;",
        "  path: string;",
        "};",
        "",
        "export const glyphVectors: Readonly<Record<string, GlyphVector>> = {",
    ]
    for name, v in vectors.items():
        lines.append(f'  "{name}": {{ width: {v["width"]}, height: {v["height"]}, path: "{v["path"]}" }},')
    lines += ["};", ""]
    out.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="用乾淨的筆畫骨架重建 glyphVectors.ts")
    parser.add_argument("--out", type=Path, default=OUTPUT_FILE)
    parser.add_argument("--stroke", type=float, default=9.0, help="骨架座標下的線寬（預設 9，約等於舊字圖的墨量）")
    parser.add_argument("--scale", type=float, default=1.2, help="骨架放大倍率（100 格 → 160 格字框）")
    parser.add_argument("--small-scale", type=float, default=0.5, help="小寫假名的縮小倍率")
    parser.add_argument("--small-stroke", type=float, default=0.75, help="小寫假名線寬相對於一般線寬的比例")
    args = parser.parse_args()
    vectors = build(args.stroke, args.scale, args.small_scale, args.small_stroke)
    write_ts(vectors, args.out)
    print(f"已寫入 {args.out}（{len(vectors)} 個字圖）")


if __name__ == "__main__":
    main()
