import { createRequire } from "node:module";
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PLAYWRIGHT_PATH || "playwright");
import * as scenes from "./scenes.mjs";
import { cfg, geo } from "./lib.mjs";

const root = path.resolve(path.dirname(new URL(import.meta.url).pathname));
const types = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript" };
const server = http.createServer((req, res) => {
  const file = path.join(root, decodeURIComponent(req.url.split("?")[0]));
  if (!file.startsWith(root) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) {
    res.writeHead(404);
    res.end();
    return;
  }
  res.writeHead(200, { "content-type": types[path.extname(file)] || "application/octet-stream" });
  fs.createReadStream(file).pipe(res);
});
await new Promise((r) => server.listen(0, "127.0.0.1", r));
const port = server.address().port;

const out = process.env.OUT_DIR || ".";
const browser = await chromium.launch({ args: ["--use-angle=swiftshader", "--use-gl=angle", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
for (const name of process.argv.slice(2)) {
  const svg = scenes[name]();
  const [W, H] = svg.match(/width="(\d+)" height="(\d+)"/).slice(1).map(Number);
  const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 2 });
  page.on("console", (m) => m.type() === "error" && console.error("page:", m.text()));
  page.on("pageerror", (e) => console.error("pageerror:", e.message));
  await page.addInitScript((data) => {
    window.__DATA = data;
  }, { geo: JSON.parse(JSON.stringify(geo)), cfg: JSON.parse(JSON.stringify(cfg)), W, H, svg });
  await page.goto(`http://127.0.0.1:${port}/scene3d.html`);
  await page.waitForFunction("window.__done === true", null, { timeout: 120000 });
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(400);
  await page.screenshot({ path: path.join(out, `${name}.png`) });
  console.log("rendered", name);
  await page.close();
}
await browser.close();
server.close();
