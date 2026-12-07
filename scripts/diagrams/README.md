# Architecture diagrams

The six images in `docs/assets/architecture/` (`hero`, `system`, `agents`, `fusion`, `platform`, `loop`) are rendered in 3D from the
scene descriptions in `scenes.mjs`, not drawn by hand. Change a scene, render
it again, and the picture follows.

```bash
cd scripts/diagrams
npm ci
npm install --no-save playwright && npx playwright install chromium
OUT_DIR=/tmp/diagrams node render.mjs hero system agents fusion platform loop
```

`render.mjs` writes one PNG per scene. Convert each to WebP at quality 86 and
keep it under 512 KB, the limit the `check-added-large-files` hook enforces.
The geometry is built with three.js 0.187.0 in headless Chromium using software
GL, so no GPU is needed. The words are a separate SVG laid over the picture, set
in DM Sans and Gelasio, so install those fonts before rendering.

The OpenChoreo logo in `hero` and `platform` is the file in `docs/assets/`, embedded unchanged.

The pictures are drawn as a transit map on a board. A line is a flow, a pillar
is a stage, and the marks say how much of it is real.

| Mark | Meaning |
| ---- | ------- |
| Solid pillar | A stage that exists |
| Pale pillar with a dashed rim | A stand-in, or something never applied |
| Green dot | Ran on a k3d cluster, not repeated and not in CI |
| Blue ring | Checked in CI on synthetic data |
