// Scene toolkit. A scene is written once as stations, tracks and notes; the
// geometry goes to the 3D builder (scene3d.js) and the text stays as a flat SVG
// laid over the picture, so the words are always sharp and aligned.
export const C = {
  paper: "#eef2f7",
  white: "#ffffff",
  ink: "#16233f",
  text: "#44516c",
  faint: "#8a97ad",
  rule: "#cfd8e4",
  indigo: "#4f46e5",
  teal: "#0d8b7d",
  amber: "#b86b00",
  rose: "#be3a5b",
  slate: "#5b6b86",
};

// How far the top of a station sits above the ground, in picture pixels.
const LIFT = 37;
const RAIL_LIFT = 21;

import fs from "node:fs";

export const geo = [];
// Per-scene settings the 3D builder needs: a board of its own size, for scenes with no header band.
export const cfg = { board: null };
export function reset() {
  geo.length = 0;
  cfg.board = null;
}

// The OpenChoreo logo is the file the repository already carries, embedded byte for byte.
const LOGO = `data:image/png;base64,${fs.readFileSync(new URL("../../docs/assets/openchoreo-logo.png", import.meta.url)).toString("base64")}`;
export const logo = (x, y, h) => `<image href="${LOGO}" x="${x}" y="${y}" width="${(h * 656) / 169}" height="${h}"/>`;

const esc = (s) => s.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");

export const track = (points, color, { width = 9, r = 30 } = {}) => {
  geo.push({ k: "track", points, color, width, r });
  return "";
};
export const dotted = (points, color = C.faint) => {
  geo.push({ k: "dotted", points, color });
  return "";
};
export const tick = (points, color = C.slate) => {
  geo.push({ k: "tick", points, color });
  return "";
};
export const arrowHead = (x, y, dir, color) => {
  geo.push({ k: "arrow", x, y, dir, color });
  return "";
};
// A small generic "platform" emblem: three stacked layers. It is not any product's mark.
export const emblem = (x, y) => {
  geo.push({ k: "emblem", x, y });
  return "";
};
export const zone = (x, y, w, h, { dashed = false, fill = "#f8fafd", edge = C.rule } = {}) => {
  geo.push({ k: "zone", x, y, w, h, dashed, fill, edge });
  return "";
};

// A station: a short cylinder with a ring. A dashed ring marks a stand-in or something never applied.
export function station(x, y, n, { color = C.ink, dashed = false, shape = "round" } = {}) {
  geo.push({ k: "station", x, y, color, dashed, shape });
  if (n === "") return "";
  return `<text x="${x}" y="${y + 6.5 - LIFT}" text-anchor="middle" class="num" fill="${color}">${esc(String(n))}</text>`;
}

export function note(x, y, lines, { anchor = "start", status = null } = {}) {
  const [title, ...rest] = lines;
  let out = `<text x="${x}" y="${y}" text-anchor="${anchor}" class="t">${esc(title)}</text>`;
  let yy = y;
  for (const line of rest) {
    yy += 22;
    out += `<text x="${x}" y="${yy}" text-anchor="${anchor}" class="d">${esc(line)}</text>`;
  }
  if (status) {
    yy += 27;
    out += marker(x, yy, status, anchor);
  }
  return out;
}

export function marker(x, y, status, anchor = "start") {
  const { kind, text } = status;
  const w = text.length * 7.4 + 22;
  const left = anchor === "middle" ? x - w / 2 : anchor === "end" ? x - w : x;
  const cx = left + 7;
  let glyph = "";
  if (kind === "ran") glyph = `<circle cx="${cx}" cy="${y - 5}" r="6" fill="${C.teal}"/>`;
  if (kind === "ci") glyph = `<circle cx="${cx}" cy="${y - 5}" r="5" fill="${C.white}" stroke="${C.indigo}" stroke-width="3.4"/>`;
  if (kind === "no") glyph = `<circle cx="${cx}" cy="${y - 5}" r="5" fill="none" stroke="${C.faint}" stroke-width="2.6" stroke-dasharray="3.4 3"/>`;
  return `${glyph}<text x="${left + 20}" y="${y}" class="s">${esc(text)}</text>`;
}

export function rail(x, y, w, h, title, sub, color) {
  geo.push({ k: "rail", x, y, w, h, color });
  return `<text x="${x + 34}" y="${y + h / 2 + 6 - RAIL_LIFT}" class="t" style="font-size:18px">${esc(title)}<tspan class="d" dx="14">${esc(sub)}</tspan></text>`;
}

export function head(title, deck) {
  return `<text x="72" y="96" class="h">${esc(title)}</text><text x="72" y="134" class="k">${esc(deck)}</text>`;
}

export function legendItem(x, y, kind, text) {
  let g = "";
  if (kind === "line") g = `<path d="M${x},${y - 5} h34" stroke="${C.indigo}" stroke-width="7" stroke-linecap="round"/>`;
  if (kind === "line2") g = `<path d="M${x},${y - 5} h34" stroke="${C.teal}" stroke-width="7" stroke-linecap="round"/>`;
  if (kind === "amber") g = `<path d="M${x},${y - 5} h34" stroke="${C.amber}" stroke-width="7" stroke-linecap="round"/>`;
  if (kind === "rose") g = `<path d="M${x},${y - 5} h34" stroke="${C.rose}" stroke-width="7" stroke-linecap="round"/>`;
  if (kind === "dots") g = `<path d="M${x},${y - 5} h34" stroke="${C.faint}" stroke-width="2.4" stroke-dasharray="1 7" stroke-linecap="round"/>`;
  if (kind === "tick") g = `<path d="M${x + 17},${y - 14} v18" stroke="${C.slate}" stroke-width="6" stroke-linecap="round"/>`;
  return g + `<text x="${x + 46}" y="${y}" class="s">${esc(text)}</text>`;
}

// The text layer: transparent, laid over the 3D picture.
export function page(W, H, body) {
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}">
<style>
  text { font-family: "DM Sans", "Inter", sans-serif; }
  .h { font-family: "Gelasio", Georgia, serif; font-weight: 700; font-size: 38px; fill: ${C.ink}; letter-spacing: -0.4px; }
  .k { font-size: 18px; fill: ${C.text}; }
  .t { font-weight: 700; font-size: 20px; fill: ${C.ink}; }
  .d { font-size: 16px; fill: ${C.text}; }
  .s { font-size: 14.5px; fill: ${C.text}; font-weight: 500; }
  .num { font-weight: 800; font-size: 18px; }
  .a { font-weight: 600; font-size: 15.5px; fill: ${C.ink}; }
  .hero { font-family: "Gelasio", Georgia, serif; font-weight: 700; font-size: 104px; fill: ${C.ink}; letter-spacing: -2px; }
  .sub { font-size: 25px; fill: ${C.text}; }
</style>
${body}
</svg>`;
}
