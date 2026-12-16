const names = {
  raw: "Released raw score",
  isotonic_A: "Global isotonic / A",
  isotonic_AB: "Global isotonic / A+B",
  mean: "Mean residual",
  score: "Score-only correction",
  composition: "Composition correction",
  sequence: "Sequence correction",
  structure: "Sequence + structure",
};
const assayNames = {
  liao: "Synthetic exons",
  fas: "FAS exon 6",
  mfass: "MFASS exons",
};
const q = new URLSearchParams(location.search);
let assay = ["liao", "fas", "mfass"].includes(q.get("assay"))
  ? q.get("assay")
  : "liao";
let candidate = q.get("candidate") || "structure",
  baseline = q.get("baseline") || "isotonic_AB",
  summary,
  index = null,
  chosen = null,
  selected = 0,
  page = 0,
  filtered = [],
  controller,
  loadTicket = 0,
  caseTicket = 0,
  undo = null,
  flowStep = 0,
  timer = null;
const indexCache = new Map(),
  blockCache = new Map();
const $ = (id) => document.getElementById(id),
  el = (tag, text, cls) => {
    const e = document.createElement(tag);
    if (text !== undefined) e.textContent = text;
    if (cls) e.className = cls;
    return e;
  };
const pp = (x) => (100 * x).toFixed(3),
  signed = (x) => (x > 0 ? "+" : "") + pp(x),
  num = (x) => x.toLocaleString("en-US");
function on(id, event, fn) {
  $(id)?.addEventListener(event, fn, { signal: controller.signal });
}
async function digest(bytes) {
  return [...new Uint8Array(await crypto.subtle.digest("SHA-256", bytes))]
    .map((x) => x.toString(16).padStart(2, "0"))
    .join("");
}
async function checked(file, hash) {
  const response = await fetch(file, { cache: "no-store" });
  if (!response.ok) throw Error("The saved evidence file could not be loaded.");
  const bytes = await response.arrayBuffer();
  if ((await digest(bytes)) !== hash.trim())
    throw Error("The saved evidence checksum does not match.");
  return JSON.parse(new TextDecoder().decode(bytes));
}
function showError(message) {
  $("status").textContent = message + " Use Retry evidence to try again.";
  $("retry").hidden = false;
  $("review").hidden = true;
}
function colors() {
  const s = getComputedStyle(document.body);
  return Object.fromEntries(
    ["ink", "muted", "rule", "accent", "peer", "paper", "panel"].map((k) => [
      k,
      s.getPropertyValue("--" + k).trim(),
    ]),
  );
}
function svg(inner, label, view = "0 0 720 360") {
  return `<svg viewBox="${view}" role="img" aria-label="${label}" xmlns="http://www.w3.org/2000/svg">${inner}</svg>`;
}
function bars(assayKey, metric, arms) {
  const a = summary.assays[assayKey],
    c = colors(),
    max = Math.max(...arms.map((k) => a.results.metrics[k][metric])) * 1.1;
  let out = "";
  arms.forEach((arm, i) => {
    const y = 32 + i * 42,
      v = a.results.metrics[arm][metric];
    out += `<text x="0" y="${y + 17}" font-size="15">${names[arm]}</text><rect x="235" y="${y}" width="${(380 * v) / max}" height="25" rx="3" fill="${arm === "isotonic_AB" ? c.peer : arm === "structure" || arm === "sequence" ? c.accent : c.rule}"/><text x="${245 + (380 * v) / max}" y="${y + 18}" font-size="15">${pp(v)}</text>`;
  });
  return svg(
    out,
    "Saved " + metric + " by method in percentage points",
    `0 0 720 ${arms.length * 42 + 55}`,
  );
}
function table(container, head, rows, caption) {
  const table = el("table");
  if (caption) table.append(el("caption", caption));
  const thead = el("thead"),
    tr = el("tr");
  head.forEach((t) => {
    const th = el("th", t);
    th.scope = "col";
    tr.append(th);
  });
  thead.append(tr);
  table.append(thead);
  const body = el("tbody");
  for (const row of rows) {
    const tr = el("tr");
    row.forEach((v) => tr.append(el("td", String(v))));
    body.append(tr);
  }
  table.append(body);
  container.replaceChildren(table);
}
function updateURL() {
  const u = new URL(location.href);
  u.searchParams.set("assay", assay);
  u.searchParams.set("candidate", candidate);
  u.searchParams.set("baseline", baseline);
  if (chosen) u.searchParams.set("case", chosen.id.slice(0, 16));
  history.replaceState(null, "", u);
}
function armOptions() {
  const arms = summary.assays[assay].arms;
  if (!arms.includes(candidate))
    candidate = assay === "liao" ? "structure" : "sequence";
  if (!arms.includes(baseline)) baseline = "isotonic_AB";
  for (const [id, value] of [
    ["candidate", candidate],
    ["baseline", baseline],
  ]) {
    $(id).replaceChildren(
      ...arms.map((k) => {
        const o = el("option", names[k]);
        o.value = k;
        return o;
      }),
    );
    $(id).value = value;
  }
}
function renderEvidence() {
  const a = summary.assays[assay],
    metric = $("metric").value;
  const hero = summary.assays.liao.results.metrics;
  const heroMax = Math.max(
    hero.score.mae,
    hero.structure.mae,
    hero.isotonic_AB.mae,
  );
  $("hero-chart").replaceChildren(
    ...["score", "structure", "isotonic_AB"].map((k) => {
      const row = el("div", undefined, "hero-row"),
        label = el("span", names[k]),
        value = el("strong", pp(hero[k].mae) + " pp"),
        track = el("div", undefined, "hero-track"),
        bar = el("span");
      bar.style.width = (100 * hero[k].mae) / heroMax + "%";
      bar.style.background =
        k === "isotonic_AB"
          ? "var(--peer)"
          : k === "structure"
            ? "var(--accent)"
            : "var(--rule)";
      track.append(bar);
      row.append(label, value, track);
      return row;
    }),
  );
  $("all-chart").innerHTML = bars(assay, metric, a.arms);
  $("finding-copy").textContent =
    assay === "liao"
      ? "The registered structure correction reduces absolute error against score-only correction by 0.575 points. It increases error by 2.082 points against global isotonic A+B. Lower RMSE is a secondary result."
      : assay === "fas"
        ? "The sequence correction improves the score-only comparison. Its absolute-error comparison with global isotonic A+B has an interval including zero. These are variants of one exon."
        : "The small gain against score-only correction shrinks under equal group weighting, with an interval including zero. Global isotonic A+B has lower absolute error.";
  const rows = Object.entries(a.results.contrasts).map(([key, v]) => {
    const [c, b] = key.split("_minus_");
    return [
      names[c] + " vs " + names[b],
      signed(v.mean_absolute_error_difference),
      "[" + v.descriptive_bootstrap_95.map(signed).join(", ") + "]",
      `${num(v.wins)} / ${num(v.ties)} / ${num(v.losses)}`,
      v.group_equal_difference == null
        ? "Not a group comparison"
        : signed(v.group_equal_difference) +
          " [" +
          v.group_cluster_bootstrap_95.map(signed).join(", ") +
          "]",
    ];
  });
  table(
    $("contrasts"),
    [
      "Comparison",
      "MAE difference / pp",
      "Descriptive 95% interval",
      "Improved / same / worsened",
      "Equal group difference / interval",
    ],
    rows,
    "Frozen comparisons. Negative differences favor the correction.",
  );
  table(
    $("metrics-table"),
    ["Method", "MAE / pp", "RMSE / pp", "Bias / pp", "Pearson"],
    a.arms.map((k) => {
      const m = a.results.metrics[k];
      return [
        names[k],
        pp(m.mae),
        pp(m.rmse),
        signed(m.bias),
        m.pearson == null ? "Undefined" : m.pearson.toFixed(4),
      ];
    }),
  );
  const old = $("slice").value;
  $("slice").replaceChildren(
    ...Object.keys(a.results.slices).map((k) => {
      const e = el("option", k.replaceAll("_", " "));
      e.value = k;
      return e;
    }),
  );
  if (a.results.slices[old]) $("slice").value = old;
  renderSlice();
  renderFlow();
}
function renderSlice() {
  const a = summary.assays[assay],
    s = a.results.slices[$("slice").value];
  if (!s) return;
  table(
    $("slice-table"),
    ["Method", "MAE / pp", "Bias / pp"],
    a.arms.map((k) => [
      names[k],
      s.n ? pp(s.metrics[k].mae) : "Undefined",
      s.n ? signed(s.metrics[k].bias) : "Undefined",
    ]),
    num(s.n) + " held-out units in this fixed slice.",
  );
}
function changeAssay(next) {
  if (next === assay) return;
  const wasOpen = index !== null;
  stopFlow();
  assay = next;
  index = null;
  chosen = null;
  page = 0;
  caseTicket++;
  loadTicket++;
  $("review").hidden = true;
  $("load-review").hidden = false;
  renderAssays();
  armOptions();
  renderEvidence();
  updateURL();
  $("status").textContent =
    "Load held-out cases for " + assayNames[assay] + ".";
  if (wasOpen) loadReview();
}
function renderAssays() {
  $("assays").replaceChildren(
    ...Object.entries(assayNames).map(([key, name]) => {
      const b = el("button", name);
      b.setAttribute("aria-pressed", String(key === assay));
      b.addEventListener("click", () => changeAssay(key), {
        signal: controller.signal,
      });
      return b;
    }),
  );
}
async function loadReview() {
  const ticket = ++loadTicket,
    active = assay;
  $("retry").hidden = true;
  $("load-review").disabled = true;
  $("status").textContent = "Checking the held-out case index…";
  try {
    const a = summary.assays[active];
    const rows =
      indexCache.get(active) || (await checked(a.index.file, a.index.sha256));
    if (ticket !== loadTicket) return;
    indexCache.set(active, rows);
    index = rows;
    $("review").hidden = false;
    $("load-review").hidden = true;
    $("status").textContent =
      "Case index checksum verified / " + num(rows.length) + " held-out units.";
    $("cohort-note").textContent =
      active === "mfass"
        ? num(a.cohort.groups) +
          " exon/sequence groups across all splits. Only held-out C units are shown."
        : num(a.cohort.units) +
          " unique sequences across all splits. Only held-out C units are shown.";
    const target = q.get("case");
    renderList(target);
  } catch (e) {
    if (ticket === loadTicket) showError(e.message);
  } finally {
    if (ticket === loadTicket) $("load-review").disabled = false;
  }
}
function difference(row) {
  const arms = summary.assays[assay].arms;
  return (
    Math.abs(row[2 + arms.indexOf(candidate)] - row[1]) -
    Math.abs(row[2 + arms.indexOf(baseline)] - row[1])
  );
}
function renderList(prefer) {
  if (!index) return;
  const search = $("search").value.trim().toLowerCase(),
    outcome = $("outcome").value;
  filtered = [];
  for (let i = 0; i < index.length; i++) {
    const r = index[i],
      d = difference(r);
    if (search && !r[0].startsWith(search)) continue;
    if (
      (outcome === "gain" && d >= -1e-12) ||
      (outcome === "loss" && d <= 1e-12) ||
      (outcome === "tie" && Math.abs(d) > 1e-12)
    )
      continue;
    filtered.push(i);
  }
  page = Math.min(page, Math.max(0, Math.ceil(filtered.length / 20) - 1));
  const shown = filtered.slice(page * 20, page * 20 + 20),
    body = $("cases");
  body.replaceChildren();
  for (const i of shown) {
    const r = index[i],
      tr = el("tr");
    if (i === selected) tr.className = "selected";
    const td = el("td"),
      button = el("button", r[0].slice(0, 10));
    button.setAttribute("aria-label", "Review case " + r[0]);
    button.addEventListener("click", () => selectCase(i), {
      signal: controller.signal,
    });
    td.append(button);
    tr.append(
      td,
      el("td", pp(r[1]) + "%"),
      el(
        "td",
        signed(difference(r)) + " pp",
        difference(r) < -1e-12 ? "good" : difference(r) > 1e-12 ? "bad" : "",
      ),
    );
    body.append(tr);
  }
  $("empty").hidden = filtered.length > 0;
  $("previous").disabled = page === 0;
  $("next").disabled = (page + 1) * 20 >= filtered.length;
  $("page-status").textContent = filtered.length
    ? `${num(page * 20 + 1)}–${num(Math.min((page + 1) * 20, filtered.length))} of ${num(filtered.length)}`
    : "0 matching cases";
  if (!filtered.length) {
    caseTicket++;
    chosen = null;
    $("case-content").hidden = true;
    $("case-status").textContent =
      "No selected case. Clear filters to continue.";
    return;
  }
  const desired = prefer
    ? filtered.find((i) => index[i][0] === prefer)
    : undefined;
  selectCase(desired ?? (shown.includes(selected) ? selected : shown[0]));
}
async function selectCase(i) {
  const ticket = ++caseTicket,
    active = assay;
  selected = i;
  chosen = null;
  $("case-content").hidden = true;
  $("case-status").textContent = "Checking the selected evidence block…";
  for (const tr of $("cases").children)
    tr.classList.toggle(
      "selected",
      tr.firstChild.textContent === index[i][0].slice(0, 10),
    );
  try {
    const b = summary.assays[active].blocks[Math.floor(i / 256)];
    const rows = blockCache.get(b.file) || (await checked(b.file, b.sha256));
    if (ticket !== caseTicket) return;
    blockCache.set(b.file, rows);
    const item = rows[i % 256];
    if (item.id.slice(0, 16) !== index[i][0])
      throw Error("The case index and saved block disagree.");
    chosen = item;
    renderCase();
    $("case-status").textContent =
      "Selected block checksum verified / held-out split C";
    $("case-content").hidden = false;
    updateURL();
  } catch (e) {
    if (ticket === caseTicket) {
      $("case-status").textContent =
        e.message + " Reload the assay using Retry evidence.";
      $("retry").hidden = false;
    }
  }
}
function noteKey() {
  return (
    "splice-ledger-v1|" +
    assay +
    "|" +
    chosen.id +
    "|" +
    candidate +
    "|" +
    baseline
  );
}
function renderCase(preserveNote = false) {
  const retainedNote = preserveNote ? $("note").value : null,
    retainedUndo = undo;
  const c = colors(),
    r = chosen,
    a = r.predictions[candidate],
    b = r.predictions[baseline];
  $("case-title").textContent = assayNames[assay] + " / " + r.id.slice(0, 10);
  $("case-id").textContent = r.id;
  const values = [
    ["Measured inclusion", r.y, c.ink],
    ["Correction", a, c.accent],
    ["Comparison", b, c.peer],
  ];
  let inner =
    '<line x1="150" y1="20" x2="500" y2="20" stroke="' +
    c.rule +
    '"/><text x="150" y="13" font-size="12">0%</text><text x="470" y="13" font-size="12">100%</text>';
  values.forEach(([label, v, color], i) => {
    const y = 52 + i * 44;
    inner += `<text x="0" y="${y + 5}" font-size="14">${label}</text><line x1="150" y1="${y}" x2="500" y2="${y}" stroke="${c.rule}"/><circle cx="${150 + 350 * v}" cy="${y}" r="6" fill="${color}"/><text x="${Math.min(150 + 350 * v + 12, 505)}" y="${y + 5}" font-size="13">${pp(v)}%</text>`;
  });
  $("rail").innerHTML = svg(
    inner,
    "Measured inclusion and selected predictions on the same scale",
    "0 0 570 175",
  );
  $("case-numbers").replaceChildren(
    ...[
      ["Correction error", Math.abs(a - r.y)],
      ["Comparison error", Math.abs(b - r.y)],
      ["Error change", Math.abs(a - r.y) - Math.abs(b - r.y)],
    ].map(([label, v], i) => {
      const d = el("div");
      d.append(
        el("strong", (i === 2 ? signed(v) : pp(v)) + " pp"),
        el("span", label),
      );
      return d;
    }),
  );
  const cg = new Set(),
    st = new Set();
  for (let j = 0; j < r.sequence.length; j++) {
    if (r.sequence.slice(j, j + 2) === "CG") {
      cg.add(j);
      cg.add(j + 1);
    }
    if (["TAA", "TAG", "TGA"].includes(r.sequence.slice(j, j + 3)))
      for (let k = 0; k < 3; k++) st.add(j + k);
  }
  $("sequence").replaceChildren(
    ...[...r.sequence].map((base, i) => {
      const s = el(
        "span",
        base,
        "base" + (cg.has(i) ? " cg" : "") + (st.has(i) ? " stop" : ""),
      );
      s.title = "Position " + (i + 1);
      return s;
    }),
  );
  renderTerms();
  table(
    $("provenance"),
    ["Field", "Saved value"],
    [
      ["Source commit", summary.upstream],
      ["Assay", assayNames[assay]],
      ["Source data rows / zero based", r.source_rows.join(", ")],
      ["Connected group", r.group],
      [
        "Released exon annotations",
        r.genes.join(", ") || "Not provided for this assay",
      ],
      ["Split", "C / not used for either fit"],
      ["CpG ratio / printed formula", r.features[3].toFixed(6)],
      ["Overlapping stop count", r.features[5]],
      [
        "Released predicted MFE",
        assay === "liao"
          ? r.mfe + " kcal/mol"
          : "Not available; excluded from this assay correction",
      ],
    ],
  );
  if (preserveNote) {
    $("note").value = retainedNote;
    undo = retainedUndo;
    $("undo").disabled = undo === null;
    return;
  }
  undo = null;
  $("undo").disabled = true;
  try {
    $("note").value = localStorage.getItem(noteKey()) || "";
    $("note-status").textContent =
      "Note is stored only in this browser for this case and method pair.";
  } catch {
    $("note").value = "";
    $("note-status").textContent =
      "Browser storage is unavailable. Export the note to keep it.";
  }
}
function renderTerms() {
  const r = chosen,
    m = summary.assays[assay].models[candidate],
    base = r.predictions.isotonic_A;
  let rows = [["Global isotonic A", signed(base) + " pp"]];
  if (m?.coef) {
    let features = [base, base * base],
      labels = ["Calibrated score", "Calibrated score squared"];
    if (candidate !== "score") {
      features.push(...r.features.slice(0, 3));
      labels.push("GC fraction", "GpC ratio", "Sequence length");
    }
    if (["sequence", "structure"].includes(candidate)) {
      features.push(r.features[3], r.features[4]);
      labels.push("CpG ratio", "Stop count / length");
    }
    if (candidate === "structure") {
      features.push(r.mfe, r.mfe * r.mfe);
      labels.push("Released MFE", "Released MFE squared");
    }
    rows.push(["Residual intercept", signed(m.intercept) + " pp"]);
    features.forEach((v, i) =>
      rows.push([
        labels[i],
        signed(((v - m.mean[i]) / m.scale[i]) * m.coef[i]) + " pp",
      ]),
    );
    rows.push([
      "Final prediction / clipped 0–100%",
      pp(r.predictions[candidate]) + "%",
    ]);
  } else
    rows = [
      [names[candidate], pp(r.predictions[candidate]) + "%"],
      [
        "Definition",
        candidate === "mean"
          ? "Global A prediction plus mean residual from B."
          : candidate === "raw"
            ? "Released SpliceAI average, clipped to the registered score interval."
            : "Global isotonic fit on the named calibration split.",
      ],
    ];
  table($("terms"), ["Component", "Contribution"], rows);
}
function saveNote() {
  if (!chosen) return;
  try {
    localStorage.setItem(noteKey(), $("note").value);
    $("note-status").textContent = "Note saved in this browser.";
  } catch {
    $("note-status").textContent =
      "Could not save in this browser. Export the note to keep it.";
  }
}
function exportMemo() {
  if (!chosen) return;
  const memo = {
    study: "Splice Ledger",
    scope: summary.scope,
    paper: summary.paper,
    upstream_commit: summary.upstream,
    scientific_seals_sha256: summary.scientific_seals_sha256,
    assay,
    correction: candidate,
    comparison: baseline,
    case: chosen,
    correction_model: summary.assays[assay].models[candidate] || null,
    review_note: $("note").value,
    metrics: summary.assays[assay].results.metrics,
    annotation_schema:
      "Historical genes key contains released ENSE exon identifiers, not gene IDs; grouping is exon/sequence-disjoint, not proven gene-disjoint.",
    limitations:
      "Fixed released data, conditional uncertainty, no clinical use or new teacher inference.",
  };
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(memo, null, 2) + "\n"], {
      type: "application/json",
    }),
  );
  const a = el("a");
  a.href = url;
  a.download =
    "splice-ledger-" + assay + "-" + chosen.id.slice(0, 10) + ".json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  $("note-status").textContent = "Review memo prepared for download.";
}
function renderFlow() {
  if (!summary) return;
  const a = summary.assays[assay],
    c = colors(),
    labels = ["Calibrate A", "Fit correction B", "Test once on C"];
  let out =
    '<defs><linearGradient id="flow-tone"><stop stop-color="' +
    c.panel +
    '"/><stop offset="1" stop-color="' +
    c.paper +
    '"/></linearGradient></defs>';
  labels.forEach((label, i) => {
    const x = 10 + i * 260;
    out += `<g class="${flowStep === i ? "flow-pulse" : ""}"><rect x="${x}" y="15" width="230" height="100" rx="10" fill="url(#flow-tone)" stroke="${i === flowStep ? c.accent : c.rule}" stroke-width="${i === flowStep ? 3 : 1}"/><text x="${x + 16}" y="48" font-size="18">${label}</text><text x="${x + 16}" y="80" font-size="17">${num(a.cohort.split["ABC"[i]])} units</text></g>`;
    if (i < 2)
      out += `<path d="M${x + 236} 65h18m-5-5 5 5-5 5" fill="none" stroke="${c.ink}"/>`;
  });
  $("proof-flow").innerHTML = svg(
    out,
    "Three disjoint data splits: calibration, correction and test",
    "0 0 800 135",
  );
  $("flow-copy").textContent = [
    "A fits the global isotonic mapping. The correction model never sees C labels.",
    "B fits a fixed residual correction. The score-only and feature corrections receive the same B labels.",
    "C is held out until evaluation. All cases in this review desk belong to C.",
  ][flowStep];
  $("flow-next").disabled = flowStep === 2;
}
function stopFlow() {
  if (timer) clearInterval(timer);
  timer = null;
  if ($("flow-play")) $("flow-play").textContent = "Play explanation";
}
function setup() {
  controller?.abort();
  controller = new AbortController();
  stopFlow();
  index = null;
  chosen = null;
  loadTicket++;
  caseTicket++;
  on("theme", "click", () => {
    document.body.classList.toggle("dark");
    $("theme").textContent = document.body.classList.contains("dark")
      ? "Day view"
      : "Night view";
    if (summary) {
      renderEvidence();
      if (chosen) renderCase(true);
    }
  });
  on("load-review", "click", loadReview);
  on("open-review", "click", () => {
    if (summary && !index) loadReview();
  });
  on("retry", "click", () => {
    if (summary) loadReview();
    else boot();
  });
  on("candidate", "change", () => {
    candidate = $("candidate").value;
    page = 0;
    renderList();
    updateURL();
  });
  on("baseline", "change", () => {
    baseline = $("baseline").value;
    page = 0;
    renderList();
    updateURL();
  });
  on("outcome", "change", () => {
    page = 0;
    renderList();
  });
  on("search", "input", () => {
    page = 0;
    renderList();
  });
  on("clear-filter", "click", () => {
    $("search").value = "";
    $("outcome").value = "all";
    page = 0;
    renderList();
  });
  on("previous", "click", () => {
    page--;
    renderList();
  });
  on("next", "click", () => {
    page++;
    renderList();
  });
  on("metric", "change", renderEvidence);
  on("slice", "change", renderSlice);
  on("save", "click", saveNote);
  on("clear", "click", () => {
    undo = $("note").value;
    $("note").value = "";
    $("undo").disabled = false;
    saveNote();
  });
  on("undo", "click", () => {
    if (undo !== null) {
      $("note").value = undo;
      undo = null;
      $("undo").disabled = true;
      saveNote();
    }
  });
  on("export", "click", exportMemo);
  on("flow-next", "click", () => {
    stopFlow();
    flowStep = Math.min(2, flowStep + 1);
    renderFlow();
  });
  on("flow-reset", "click", () => {
    stopFlow();
    flowStep = 0;
    renderFlow();
  });
  on("flow-play", "click", () => {
    if (timer) {
      stopFlow();
      return;
    }
    if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
      flowStep = Math.min(2, flowStep + 1);
      renderFlow();
      return;
    }
    flowStep = 0;
    renderFlow();
    $("flow-play").textContent = "Pause explanation";
    timer = setInterval(() => {
      flowStep++;
      renderFlow();
      if (flowStep === 2) stopFlow();
    }, 1500);
  });
  document.addEventListener(
    "visibilitychange",
    () => {
      if (document.hidden) stopFlow();
    },
    { signal: controller.signal },
  );
  window.addEventListener(
    "scroll",
    () => {
      const r = $("proof-flow").getBoundingClientRect();
      if (r.bottom < 0 || r.top > innerHeight) stopFlow();
    },
    { signal: controller.signal },
  );
  if (summary) {
    renderAssays();
    armOptions();
    renderEvidence();
    $("review").hidden = true;
    $("load-review").hidden = false;
    $("status").textContent =
      "Choose Load held-out cases to download the selected assay.";
  }
}
async function boot() {
  setup();
  const ticket = loadTicket;
  try {
    const r = await fetch("data.sha256", { cache: "no-store" });
    if (!r.ok) throw Error("The evidence checksum file could not be loaded.");
    const hash = await r.text();
    summary = await checked("data.json", hash);
    if (ticket !== loadTicket) return;
    renderAssays();
    armOptions();
    renderEvidence();
    if (q.has("case")) loadReview();
  } catch (e) {
    showError(e.message);
  }
}
document.addEventListener("study:restore", setup);
const dot = document.querySelector(".cursor-dot"),
  ring = document.querySelector(".cursor-ring");
let cursorTimer;
window.addEventListener("pointermove", (e) => {
  if (!matchMedia("(hover:hover) and (pointer:fine)").matches) return;
  document.body.classList.add("cursor-on");
  for (const n of [dot, ring]) {
    n.style.left = e.clientX + "px";
    n.style.top = e.clientY + "px";
    n.style.transform = "translate(-50%,-50%)";
    n.classList.add("cursor-visible");
  }
  clearTimeout(cursorTimer);
  cursorTimer = setTimeout(() => {
    document.body.classList.remove("cursor-on");
    dot.classList.remove("cursor-visible");
    ring.classList.remove("cursor-visible");
  }, 1800);
});
boot();
