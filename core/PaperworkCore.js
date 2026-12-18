/*
 * Portable document workflow. Pure ES2020, no DOM, file access or native handles.
 * The only data crossing a runtime boundary is JSON metadata (never PDF bytes).
 * Adapters inspect documents and implement the requested PDF primitives.
 */
var PaperworkCore = (() => {
  "use strict";

  // Primary output, not its transport container. A host may zip per-page files.
  const tools = {
    order:    { action: "compose", format: "pdf" },
    merge:    { action: "compose", format: "pdf", minimum: 2, multiple: true },
    rotate:   { action: "compose", format: "pdf" },
    images:   { action: "compose", format: "pdf", multiple: true },
    split:    { action: "split", format: "pdf", perPage: true },
    png:      { action: "raster", format: "png", perPage: true },
    jpg:      { action: "raster", format: "jpg", perPage: true },
    text:     { action: "text", format: "txt" },
    ocr:      { action: "ocr", format: "txt", dpi: 200 },
    compress: { action: "compress", format: "pdf", dpi: 120 },
    word:     { action: "word", format: "docx" },
    office:   { action: "office", format: "pdf" },
    forms:    { action: "forms", format: "pdf" },
    flatten:  { action: "flatten", format: "pdf" },
    protect:  { action: "protect", format: "pdf" },
    unlock:   { action: "unlock", format: "pdf" },
    clean:    { action: "clean", format: "pdf" },
    number:   { action: "stamp", format: "pdf" },
    watermark:{ action: "stamp", format: "pdf" }
  };
  const maxPages = 10000;
  const check = (condition, message) => { if (!condition) throw new Error(message); };
  const validIndex = (n, size) => Number.isSafeInteger(n) && n >= 0 && n < size;

  function parseRange(spec, count) {
    check(typeof spec === "string" && spec.length <= 100000, "Invalid page range.");
    const selection = [];
    for (const part of spec.split(",")) {
      const match = /^\s*(\d+)\s*(?:-\s*(\d+)\s*)?$/.exec(part);
      check(match, "Check page numbers and ranges.");
      const start = Number(match[1]), end = Number(match[2] || match[1]);
      check(start >= 1 && end >= start && end <= count, "Check page numbers and ranges.");
      check(selection.length + end - start + 1 <= maxPages, "Too many pages.");
      for (let i = start; i <= end; i++) selection.push({ source: 0, index: i - 1 });
    }
    return selection;
  }

  function degrees(angle) {
    check(Number.isSafeInteger(angle) && angle % 90 === 0, "Use a multiple of 90 degrees.");
    return ((angle % 360) + 360) % 360;
  }

  // Geometry uses the visible, rotated crop box in points, with the origin
  // at top left. Positive angles rise from left to right.
  const defaults = Object.freeze({
    color: "#354052", opacity: 30, angle: 30, size: 48, position: "center"
  });
  function watermark(options = {}) {
    check(options && typeof options === "object" && !Array.isArray(options) &&
      Object.keys(options).every(k => Object.hasOwnProperty.call(defaults, k)), "Invalid watermark settings.");
    const style = { ...defaults, ...options };
    check(typeof style.color === "string" && /^#[0-9a-f]{6}$/i.test(style.color), "Choose a hex color.");
    for (const [key, min, max] of [["opacity", 1, 100], ["size", 8, 144], ["angle", -180, 180]]) {
      check(Number.isInteger(style[key]) && style[key] >= min && style[key] <= max,
        "Choose " + key + " from " + min + " to " + max + ".");
    }
    check(["top", "bottom", "left", "right", "center"].includes(style.position), "Invalid watermark position.");
    return style;
  }

  function place(style, width, height, emWidth) {
    check([width, height, emWidth].every(v => Number.isFinite(v) && v > 0), "Cannot measure watermark.");
    const theta = style.angle * Math.PI / 180;
    const c = Math.abs(Math.cos(theta)), s = Math.abs(Math.sin(theta));
    const boxW = c * emWidth + s * 1.2, boxH = s * emWidth + c * 1.2;
    const size = Math.min(style.size, width * .90 / boxW, height * .90 / boxH);
    const dx = (width * .90 - size * boxW) / 2, dy = (height * .90 - size * boxH) / 2;
    const pos = style.position;
    return {
      size, x: width / 2 + (pos === "left" ? -dx : pos === "right" ? dx : 0),
      y: height / 2 + (pos === "top" ? -dy : pos === "bottom" ? dy : 0)
    };
  }

  function plan(request) {
    const { tool, sources, range, selection, rotation = 0, dpi = 150, searchablePDF = false } = request;
    check(typeof tool === "string" && Object.prototype.hasOwnProperty.call(tools, tool), "Unknown tool.");
    const rule = tools[tool];
    check(Array.isArray(sources) && sources.length > 0, "Choose at least one file.");
    check(sources.length <= maxPages, "Too many files.");
    let total = 0;
    for (const source of sources) {
      check(source && Number.isSafeInteger(source.count) && source.count > 0, "Empty document.");
      total += source.count;
    }
    check(range === undefined || (selection === undefined && sources.length === 1), "Ambiguous page selection.");
    let selected = range === undefined ? selection : parseRange(range, sources[0].count);
    if (selected === undefined) {
      check(total <= maxPages, "Too many pages.");
      selected = [];
      sources.forEach(({ count }, source) => {
        for (let index = 0; index < count; index++) selected.push({source, index});
      });
    }
    check(Array.isArray(selected) && selected.length > 0, "Choose at least one page.");
    check(selected.length <= maxPages, "Too many pages.");
    const format = tool === "ocr" && searchablePDF ? "pdf" : rule.format;
    const resolution = rule.action === "raster" ? dpi :
      tool === "ocr" && searchablePDF ? 300 : (rule.dpi || 0);
    if (rule.action === "raster") {
      check(Number.isInteger(resolution) && resolution >= 1 && resolution <= 600, "Choose a resolution from 1 to 600 DPI.");
    }
    const mark = tool === "watermark" ? watermark(request.watermark) : undefined;
    const used = new Set();
    const pages = selected.map(({ source, index, turns = 0 }, position) => {
      check(validIndex(source, sources.length) && validIndex(index, sources[source].count), "Page outside document.");
      check(Number.isSafeInteger(turns), "Invalid page rotation.");
      used.add(source);
      const angles = sources[source].rotations;
      const base = angles === undefined ? 0 : angles[index];
      const angle = degrees(degrees(base) + degrees(rotation) + (turns % 4) * 90);
      const name = "page-" + String(position + 1).padStart(4, "0") + "." + format;
      const page = { source, index, rotation: angle, name };
      if (mark && request.metrics) page.placement = place(mark, ...request.metrics[position]);
      return page;
    });
    check(used.size >= (rule.minimum || 1), "Choose at least two PDFs to merge.");
    return {
      ...(mark ? { watermark: mark } : {}),
      version: 1, action: rule.action, format, pages,
      dpi: resolution, quality: rule.action === "compress" ? 0.75 : 0.95,
      archive: !!rule.perPage && (pages.length > 1 || tool === "split"),
      filename: (tool === "compress" ? "Compressed" : "Paperwork") + "." + format,
    };
  }

  // Pass input as an argument to this function, never interpolate it into source.
  function planJSON(input) {
    try { return JSON.stringify({ result: plan(JSON.parse(input)) }); }
    catch (error) { return JSON.stringify({ error: error.message }); }
  }
  return Object.freeze({ plan, planJSON, parseRange, tools, watermark, place });
})();
if (typeof module !== "undefined") module.exports = PaperworkCore;
