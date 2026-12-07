import { C, arrowHead, cfg, dotted, head, legendItem, logo, marker, note, page, rail, reset, station, tick, track, zone } from "./lib.mjs";

const above = (x, y, lines, status, opts = {}) => {
  const k = lines.length - 1;
  const base = y - 66 - 22 * k - (status ? 27 : 0);
  return note(x, base, lines, { anchor: "middle", status, ...opts });
};

export function system() {
  reset();
  const W = 1600;
  const H = 1010;
  const T = 385;
  const A = [610, 295];
  const B = [700, 490];
  const xs = { src: 130, ing: 360, fork: 500, merge: 830, fus: 975, gov: 1215, dash: 1450 };
  let s = head("How a claim becomes a verified record", "Every stage reads and writes one append-only store. No model does any arithmetic.");

  for (const x of [xs.ing, A[0], B[0], xs.fus, xs.gov, xs.dash]) {
    s += dotted([[x, x === A[0] ? A[1] : x === B[0] ? B[1] : T], [x, 815]]);
  }
  for (const x of [xs.ing, A[0], B[0], xs.gov]) {
    const y0 = x === A[0] ? A[1] : x === B[0] ? B[1] : T;
    s += tick([[x, y0], [x, 655]]);
  }
  s += track([[xs.src, T], [xs.fork, T]], C.ink, {});
  s += track([[xs.fork, T], [xs.fork, A[1]], [xs.merge, A[1]], [xs.merge, T]], C.indigo, { r: 34 });
  s += track([[xs.fork, T], [xs.fork, B[1]], [xs.merge, B[1]], [xs.merge, T]], C.teal, { r: 34 });
  s += track([[xs.merge, T], [xs.dash, T]], C.ink, {});

  s += rail(300, 655, 1000, 62, "Provider seam", "mock by default; anthropic and replay are opt-in", C.slate);
  s += rail(72, 815, 1456, 66, "Store", "SQLite, append-only. Every change is a new version.", C.ink);

  s += station(xs.src, T, 1) + station(xs.ing, T, 2);
  s += station(A[0], A[1], "3a", { color: C.indigo }) + station(B[0], B[1], "3b", { color: C.teal });
  s += station(xs.fus, T, 4) + station(xs.gov, T, 5) + station(xs.dash, T, 6);

  s += above(xs.src, T, ["Sources", "md, txt and json files"]);
  s += above(xs.ing, T, ["Ingestion", "Every claim must cite a span", "that really holds it"]);
  s += above(A[0], A[1], ["Half A: provenance", "Decisions and assumptions;", "predicates that expire"]);
  s += note(B[0] + 40, B[1] + 66, ["Half B: calibration", "Estimates against", "outcomes; the bias is", "arithmetic only"]);
  s += above(xs.fus, T, ["Fusion", "A missed estimate can", "invalidate a decision"]);
  s += above(xs.gov, T, ["Governance", "Challenger, curator and", "the abstention gate"]);
  s += above(xs.dash, T, ["Dashboard", "Read-only: GET only"]);

  s += legendItem(72, 950, "line", "Provenance");
  s += legendItem(330, 950, "line2", "Calibration, arithmetic only");
  s += legendItem(760, 950, "dots", "Reads and writes the store");
  s += legendItem(1150, 950, "tick", "Calls a model through the seam");
  return page(W, H, s);
}

export function platform() {
  reset();
  const W = 1600;
  const H = 924;
  const T = 430;
  const xs = [190, 430, 670, 910, 1150, 1390];
  let s = head("Praxis on OpenChoreo: how far to trust an AI SRE agent", "Run once on a k3d cluster. The agent is scripted. AWS was never applied.");

  s += zone(72, 160, 1456, 360);
  s += logo(96, 176, 44);
  s += `<text x="272" y="213" class="t">v1.3.4 on k3d</text>`;
  s += track([[xs[0], T], [xs[5], T]], C.ink, {});
  s += track([[xs[5], T], [xs[5], 640]], C.ink, {});

  const ran = { kind: "ran", text: "Ran on k3d" };
  const defs = [
    ["Victim service", ["Fault-injectable service", "running as an OpenChoreo", "Component"], ran, false],
    ["Scripted agent", ["Stands in for OpenChoreo's", "RCA agent in the", "game day"], { kind: "no", text: "Stand-in, not the real agent" }, true],
    ["RCA report", ["praxis-rca-v1: diagnosis,", "stated confidence and", "assumptions"], ran, false],
    ["Assumption checks", ["Held, breached or", "unverifiable; a metric", "nobody recorded is not held"], ran, false],
    ["Review", ["Right or wrong. The game", "day takes it from the", "injected fault"], ran, false],
    ["Trust", ["Hit rate against stated", "confidence; no number", "below 5 reviewed"], ran, false],
  ];
  defs.forEach(([title, desc, status, dashed], i) => {
    s += station(xs[i], T, i + 1, { dashed });
    s += above(xs[i], T, [title, ...desc], status);
  });

  s += station(xs[5], 660, 7);
  s += note(xs[5] - 50, 654, ["Agent calibration page", "Read-only dashboard view"], { anchor: "end", status: { kind: "ci", text: "Checked in CI on synthetic data" } });

  s += zone(72, 600, 860, 170, { dashed: true, fill: "#f3f6fa", edge: C.faint });
  s += station(150, 685, "", { dashed: true, color: C.faint });
  s += note(206, 672, ["AWS EKS on Spot", "Terraform and a teardown script are written.", "No AWS account has been touched."], { status: { kind: "no", text: "Never applied" } });

  s += marker(72, 858, { kind: "ran", text: "Ran on k3d, not repeated and not in CI" });
  s += marker(520, 858, { kind: "ci", text: "Checked in CI on synthetic data" });
  s += marker(900, 858, { kind: "no", text: "Stand-in, or not applied" });
  return page(W, H, s);
}

export function loop() {
  reset();
  const W = 1600;
  const H = 900;
  const [x0, x1, y0, y1] = [450, 1250, 330, 710];
  const cx = (x0 + x1) / 2;
  const cy = (y0 + y1) / 2;
  let s = head("The trust loop: a report is read with the record of the last ones", "Every step after the report is arithmetic or a person. No model grades a model.");

  const R = 110;
  s += track([[cx, y1], [x1, y1], [x1, y0], [cx, y0]], C.ink, { r: R });
  s += track([[cx, y1], [x0, y1], [x0, y0], [cx, y0]], C.amber, { r: R });
  s += arrowHead(cx + 215, y0, "right", C.ink);
  s += arrowHead(x1, cy + 70, "down", C.ink);
  s += arrowHead(cx - 215, y1, "left", C.amber);
  s += arrowHead(x0, cy - 70, "up", C.amber);

  s += station(cx, y0, 1) + station(x1, cy, 2) + station(cx, y1, 3, { color: C.rose }) + station(x0, cy, 4, { color: C.amber });
  s += `<text x="${(x0 + cx) / 2}" y="${y0 - 22}" text-anchor="middle" class="s" fill="${C.amber}" style="fill:${C.amber}">The next report is weighed by this</text>`;
  s += above(cx, y0, ["Agent report", "Diagnosis, stated confidence,", "and the assumptions it rests on"]);
  s += note(x1 + 46, cy - 10, ["Assumption checks", "Each predicate against later", "telemetry: held, breached", "or unverifiable"]);
  s += note(cx, y1 + 66, ["Review", "A person says right or wrong"], { anchor: "middle" });
  s += note(x0 - 46, cy - 10, ["Trust", "Hit rate against stated", "confidence, with n shown;", "no number below 5 reviewed"], { anchor: "end" });

  const px = cx - 245;
  const py = cy - 100;
  s += zone(px, py, 490, 200, { fill: C.white, raised: true });
  s += '<g transform="translate(0,-16)">';
  s += `<text x="${px + 28}" y="${py + 42}" class="t">Said against earned</text>`;
  const bar = (yy, label, pct, color) =>
    `<text x="${px + 28}" y="${yy + 5}" class="d">${label}</text>` +
    `<rect x="${px + 170}" y="${yy - 10}" width="230" height="14" rx="7" fill="${C.paper}"/>` +
    `<rect x="${px + 170}" y="${yy - 10}" width="${230 * pct}" height="14" rx="7" fill="${color}"/>` +
    `<text x="${px + 462}" y="${yy + 5}" text-anchor="end" class="t" style="font-size:18px">${Math.round(pct * 100)}%</text>`;
  s += bar(py + 84, "Agent said", 0.83, C.faint);
  s += bar(py + 122, "Actually right", 0.75, C.indigo);
  s += `<text x="${px + 28}" y="${py + 168}" class="s">k3d game day: 16 incidents, scripted agent.</text>`;
  s += `<text x="${px + 28}" y="${py + 188}" class="s">It checks the pipeline. It is not a finding about any agent.</text>`;
  s += "</g>";
  return page(W, H, s);
}

// ---------------------------------------------------------------- hero

export function hero() {
  reset();
  const W = 1200;
  const H = 470;
  cfg.board = { x0: 24, y0: 24, x1: 1176, y1: 446 };
  const [yA, yB, yM] = [190, 330, 260];
  let s = `<text x="72" y="172" class="hero">Praxis</text>`;
  s += `<text x="76" y="226" class="sub">Decisions and estimates,</text>`;
  s += `<text x="76" y="260" class="sub">made to argue with each other.</text>`;
  s += `<text x="76" y="352" class="s">Also runs on</text>`;
  s += logo(76, 366, 42);

  s += track([[650, yA], [880, yA], [880, yM]], C.indigo, { r: 34 });
  s += track([[650, yB], [880, yB], [880, yM]], C.teal, { r: 34 });
  s += track([[880, yM], [1040, yM]], C.ink, {});
  s += station(650, yA, "", { color: C.indigo }) + station(650, yB, "", { color: C.teal }) + station(1040, yM, "", { color: C.rose });
  s += above(650, yA, ["Decision", "Its assumptions expire"]);
  s += note(650, yB + 66, ["Estimate", "Scored when the outcome arrives"], { anchor: "middle" });
  s += above(1040, yM, ["Still on solid ground?", "A missed estimate can", "invalidate a decision"]);
  return page(W, H, s);
}

// ---------------------------------------------------------------- fusion

export function fusion() {
  reset();
  const W = 1200;
  const H = 970;
  const [rowA, rowB, mid, ret] = [335, 525, 430, 735];
  const [xDec, xAss, xPred, xEst, xBias, xMerge, xGem, xFork, xOut] = [130, 360, 590, 360, 590, 770, 865, 960, 1060];
  let s = head("The fusion mechanism", "A finding is raised only if the verdict flips: the raw estimate passes, the calibrated one fails.");

  s += track([[xDec, rowA], [xMerge, rowA], [xMerge, mid]], C.indigo, { r: 34 });
  s += track([[xAss, rowA], [xEst, rowB], [xMerge, rowB], [xMerge, mid]], C.teal, { r: 34 });
  s += track([[xMerge, mid], [xFork, mid]], C.ink, {});
  s += track([[xFork, mid], [xFork, rowA], [xOut, rowA]], C.rose, { r: 34 });
  s += track([[xFork, mid], [xFork, rowB], [xOut - 38, rowB]], C.faint, { r: 34 });
  s += track([[1000, ret], [xDec, ret], [xDec, rowA]], C.amber, { r: 70 });
  s += arrowHead(xDec, 560, "up", C.amber);

  s += station(xDec, rowA, "1", { color: C.indigo }) + station(xAss, rowA, "2", { color: C.indigo }) + station(xPred, rowA, "3", { color: C.indigo });
  s += station(xEst, rowB, "4", { color: C.teal }) + station(xBias, rowB, "5", { color: C.teal });
  s += station(xGem, mid, "6", { shape: "gem" });
  s += station(xOut, rowA, "7", { color: C.rose }) + station(xOut, rowB, "", { dashed: true, color: C.faint });
  s += station(1000, ret, "", { color: C.amber }) + station(560, ret, "", { color: C.amber });

  s += above(xDec, rowA, ["Decision", "What was decided"]);
  s += above(xAss, rowA, ["Assumption", "A claim the decision", "rests on"]);
  s += above(xPred, rowA, ["Predicate", "The assumption as a test,", "e.g. migration_weeks ≤ 6"]);
  s += note(xEst, rowB + 66, ["Estimate", "The assumption's own", "number, e.g. 5 weeks"], { anchor: "middle" });
  s += note(xBias, rowB + 66, ["BiasDetective", "A factor from past outcomes;", "none below 5 outcomes"], { anchor: "middle" });
  s += note(xGem, mid + 70, ["Evaluate twice", "raw, then calibrated"], { anchor: "middle" });
  s += above(xOut, rowA, ["StaleDecision", "Verdict flipped: a", "projection, not a breach"]);
  s += note(xOut, rowB + 66, ["Nothing filed", "Merely corrected"], { anchor: "middle" });
  s += note(1000, ret + 66, ["Outcome misses", "The estimate was wrong"], { anchor: "middle" });
  s += note(560, ret + 66, ["CollateralAgent", "Walks the impact graph back", "to every decision that", "leaned on the estimate"], { anchor: "middle" });

  s += legendItem(72, 914, "line", "Provenance");
  s += legendItem(262, 914, "line2", "Calibration, arithmetic only");
  s += legendItem(612, 914, "amber", "Traced back from a missed outcome");
  s += legendItem(990, 914, "rose", "Finding raised");
  return page(W, H, s);
}

// ---------------------------------------------------------------- agents

export function agents() {
  reset();
  const W = 1200;
  const H = 990;
  let s = head("Who does what, stage by stage", "Nothing reaches a model except through the provider seam. The two marked arithmetic never call one.");

  const agent = (x, y, name, color, extra = "") => {
    let out = station(x, y, "", { color });
    out += `<text x="${x}" y="${y + 40}" text-anchor="middle" class="a">${name}</text>`;
    if (extra) out += `<text x="${x}" y="${y + 59}" text-anchor="middle" class="s" style="fill:${color}">${extra}</text>`;
    return out;
  };
  const title = (x, y, t, sub) => `<text x="${x}" y="${y}" class="t">${t}</text>` + (sub ? `<text x="${x}" y="${y + 22}" class="d">${sub}</text>` : "");

  // zones
  s += zone(72, 166, 1056, 124, { fill: "#eef1f6", edge: C.rule });
  s += zone(72, 332, 516, 394, { fill: "#eceefd", edge: "#c9ccf2" });
  s += zone(612, 332, 516, 394, { fill: "#e6f4f2", edge: "#b9dcd7" });
  s += zone(72, 758, 516, 156, { fill: "#fbf1e3", edge: "#ecd2a8" });
  s += zone(612, 758, 516, 156, { fill: "#eef0f4", edge: C.rule });

  // flow between the zones
  s += track([[330, 288], [330, 334]], C.indigo, { width: 7 }) + arrowHead(330, 314, "down", C.indigo);
  s += track([[870, 288], [870, 334]], C.teal, { width: 7 }) + arrowHead(870, 314, "down", C.teal);
  s += track([[330, 726], [330, 760]], C.indigo, { width: 7 }) + arrowHead(330, 742, "down", C.indigo);
  s += track([[870, 726], [870, 742], [470, 742], [470, 760]], C.teal, { width: 7, r: 14 }) + arrowHead(470, 750, "down", C.teal);

  // rows inside the zones
  s += track([[430, 238], [870, 238]], C.ink, {});
  s += track([[215, 415], [445, 415]], C.indigo, { width: 7 }) + track([[215, 515], [445, 515]], C.indigo, { width: 7 }) + track([[215, 615], [445, 615]], C.indigo, { width: 7 });
  s += track([[755, 415], [985, 415]], C.teal, { width: 7 }) + track([[755, 615], [985, 615]], C.teal, { width: 7 });
  s += track([[215, 858], [1055, 858]], C.ink, {});

  s += title(96, 202, "Ingestion", "Nothing enters the store unverified");
  s += agent(430, 238, "SourceAdapter", C.ink) + agent(650, 238, "SegmenterAgent", C.ink) + agent(870, 238, "VerifierAgent", C.ink);

  s += title(96, 368, "Half A: provenance", "Decisions and the assumptions under them");
  s += agent(215, 450, "DecisionScout", C.indigo) + agent(445, 450, "DecisionStructurer", C.indigo);
  s += agent(215, 550, "AssumptionExtractor", C.indigo) + agent(445, 550, "AssumptionFormalizer", C.indigo);
  s += agent(215, 650, "AssumptionMonitor", C.indigo) + agent(445, 650, "ContradictionDetector", C.indigo);

  s += title(636, 368, "Half B: calibration", "Estimates scored against outcomes");
  s += agent(755, 450, "EstimateExtractor", C.teal) + agent(985, 450, "WorkClassifier", C.teal);
  s += agent(755, 550, "OutcomeMatcher", C.teal);
  s += agent(755, 650, "BiasDetective", C.teal, "arithmetic") + agent(985, 650, "ScoringAgent", C.teal, "arithmetic");

  s += title(96, 794, "Fusion layer", "");
  s += agent(215, 858, "FusionBridge", C.amber) + agent(365, 858, "CollateralAgent", C.amber) + agent(515, 858, "ReviewTriageAgent", C.amber);
  s += title(636, 794, "Governance", "");
  s += agent(755, 858, "ChallengerAgent", C.slate) + agent(905, 858, "CuratorAgent", C.slate) + agent(1055, 858, "AbstentionGate", C.slate);
  return page(W, H, s);
}
