import assert from "node:assert/strict";
import { test } from "node:test";
import { getCanvasLayout, MAX_GLYPHS } from "../src/converter.ts";
import { glyphMap } from "../src/glyphs.ts";
import { glyphSvg, maxGlyphsFor } from "../src/glyphSvg.ts";
import { kanaSets } from "../src/kanaKeys.ts";

test("capacity matches the documented limits for each spacing value", () => {
  assert.equal(maxGlyphsFor("horizontal", 25), 36);
  assert.equal(maxGlyphsFor("vertical", 48), 62);
  for (const crop of [0, 10, 25, 40, 48]) {
    const limit = maxGlyphsFor("horizontal", crop);
    assert.ok(limit <= MAX_GLYPHS);
    assert.doesNotThrow(() => getCanvasLayout(limit, "horizontal", crop));
    if (limit < MAX_GLYPHS) assert.throws(() => getCanvasLayout(limit + 1, "horizontal", crop));
  }
});

test("glyph SVG previews use the same layout as the canvas", () => {
  const layers = [glyphMap.ha, glyphMap.n, glyphMap.ga];
  const svg = glyphSvg(layers);
  const { width, height } = getCanvasLayout(layers.length, "horizontal", 25);
  assert.match(svg, new RegExp(`viewBox="0 0 ${width} ${height}"`));
  // ha, n, ga plus the voiced mark on ga.
  assert.equal(svg.match(/<path /g)?.length, 4);
  assert.match(glyphSvg([glyphMap.ga], { direction: "vertical" }), /translate\(0 91\)/);
});

test("every kana pad key inserts text that converts to exactly one glyph", () => {
  for (const set of kanaSets) {
    for (const kana of set.rows.flat().filter(Boolean)) {
      assert.ok(glyphMap[kana], kana);
      assert.doesNotThrow(() => glyphSvg([glyphMap[kana]]), kana);
    }
  }
});
