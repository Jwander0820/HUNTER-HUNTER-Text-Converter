import { getCanvasLayout, glyphSize, markHorizontal, markSize, markVertical, MAX_GLYPHS } from "./converter.ts";
import type { Direction } from "./converter.ts";
import type { GlyphLayer } from "./glyphs.ts";
import { glyphVectors } from "./glyphVectors.ts";

type SvgOptions = {
  /** Extra SVG attributes such as class or aria-hidden. */
  attributes?: string;
  /** Overlap between glyphs, same scale as the converter's spacing slider. */
  crop?: number;
  direction?: Direction;
  /** Inset applied to every side of the viewBox to trim glyph padding. */
  inset?: number;
};

/**
 * Builds an inline SVG from the same vector paths the canvas uses, so UI
 * previews (key caps, the decoder strip, the wordmark) match the PNG output.
 */
export function glyphSvg(layers: readonly GlyphLayer[], options: SvgOptions = {}): string {
  const direction = options.direction ?? "horizontal";
  const crop = options.crop ?? 25;
  const inset = options.inset ?? 0;
  const { width, height, step } = getCanvasLayout(layers.length, direction, crop);
  const paths = layers
    .map((layer, index) => {
      const x = direction === "horizontal" ? index * step : 0;
      const y = direction === "horizontal" ? 0 : index * step;
      return layerPaths(layer, x, y, direction);
    })
    .join("");
  const box = `${inset} ${inset} ${width - inset * 2} ${height - inset * 2}`;
  return `<svg viewBox="${box}" fill="currentColor" ${options.attributes ?? ""}>${paths}</svg>`;
}

/** The longest glyph run that stays within the canvas limit for a spacing value. */
export function maxGlyphsFor(direction: Direction, crop: number): number {
  for (let length = MAX_GLYPHS; length > 0; length -= 1) {
    try {
      getCanvasLayout(length, direction, crop);
      return length;
    } catch {
      // Keep shrinking until the layout fits.
    }
  }
  return 0;
}

function layerPaths(layer: GlyphLayer, x: number, y: number, direction: Direction): string {
  let markup = vectorPath(layer[0], x, y, glyphSize);
  if (layer[1]) {
    const offset = direction === "horizontal" ? markHorizontal : markVertical;
    markup += vectorPath(layer[1], x + offset.x, y + offset.y, markSize);
  }
  return markup;
}

function vectorPath(filename: string, x: number, y: number, size: number): string {
  const vector = glyphVectors[filename];
  if (!vector) {
    throw new Error(`Missing glyph vector: ${filename}`);
  }
  const scaleX = round(size / vector.width);
  const scaleY = round(size / vector.height);
  return `<path fill-rule="evenodd" transform="translate(${round(x)} ${round(y)}) scale(${scaleX} ${scaleY})" d="${vector.path}"/>`;
}

function round(value: number): number {
  return Math.round(value * 1000) / 1000;
}
