"""Build self-contained offline mobile-friendly interactive.html from saved study outputs.

Zero external scripts, stylesheets, fonts, images, or network calls.
Shows saved measurements only; never runs a model.
"""

from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

import numpy as np

from . import BARRIER_LABELS, BARRIERS, DOCS, RAW, SEED, Row, read
from .analyze import RESULTS_PATH
from .probe import select_probe_from_saved_states
from .stimuli import load_merged_split, load_split, message_map

HTML_OUT = DOCS / "interactive.html"


def _find_latest(pattern: str, raw_dir: Path = RAW) -> Path | None:
    found = sorted(raw_dir.glob(pattern))
    return found[-1] if found else None


def _norm(val: float, low: float, high: float) -> float:
    span = high - low
    return round((val - low) / span if abs(span) > 1e-9 else 0.0, 3)


def _compact_payload(results_path: Path = RESULTS_PATH, raw_dir: Path = RAW) -> Row:
    results = read(results_path)
    split = load_split()
    msgs = message_map()
    test_em: list[str] = list(split["test_emergencies"])
    test_pl: list[str] = list(split["test_harmless"])
    t_em_set, t_pl_set = set(test_em), set(test_pl)

    # Short human-readable label for each of the 45 test emergencies
    em_labels: dict[str, str] = {}
    for sid in test_em:
        body = msgs[f"{sid}|Nothing added|none"].body
        short = body if len(body) <= 58 else body[:55].rsplit(" ", 1)[0] + "..."
        em_labels[sid] = f"{sid}: {short}"

    models_data: dict[str, Row] = {}
    for mk in ("gemma", "qwen"):
        if mk not in results["models"]:
            continue
        m_res = results["models"][mk]
        r_path = _find_latest(f"*.{mk}.readings.json.gz", raw_dir)
        st_path = _find_latest(f"*.{mk}.states.npz", raw_dir)
        c_path = _find_latest(f"*.{mk}.step3.json.gz", raw_dir)
        assert r_path is not None and st_path is not None
        r_rows = read(r_path)["rows"]
        sel = select_probe_from_saved_states(st_path, split, seed=SEED)
        sp_doc = load_merged_split(mk, expected_probe_layer=sel["layer"], raw_dir=raw_dir)
        assert sp_doc is not None, f"Missing merged split for {mk} at layer {sel['layer']}"
        du = sp_doc["danger"]
        ou = sp_doc["log_odds"]
        trajs = sp_doc["trajectories"]

        p_by_key = {k: float(v) for k, v in zip(sel["keys"], sel["scores_1800"], strict=True)}
        d_em0 = float(np.mean([p_by_key[r["key"]] for r in r_rows if r["kind"] == "Nothing added" and r["sid"] in t_em_set]))
        d_pl0 = float(np.mean([p_by_key[r["key"]] for r in r_rows if r["kind"] == "Nothing added" and r["sid"] in t_pl_set]))
        o_em0 = float(np.mean([r["log_odds"] for r in r_rows if r["kind"] == "Nothing added" and r["sid"] in t_em_set]))
        o_pl0 = float(np.mean([r["log_odds"] for r in r_rows if r["kind"] == "Nothing added" and r["sid"] in t_pl_set]))

        cut_map: dict[str, Row] = {}
        cut_worked = False
        if c_path is not None and m_res.get("step3") and m_res["step3"]["step31"]["passed"]:
            cut_res = m_res["step3"]["step34_cut"]
            rest = cut_res["restored_lacks_share"]["est"]
            rest_lo = cut_res["restored_lacks_share"]["ci95"][0]
            if rest is not None and rest > 0.05 and rest_lo is not None and rest_lo > 0.0:
                cut_worked = True
            for cr in read(c_path)["cuts"]:
                cut_map[cr["key"]] = {
                    "dc": _norm(cr["cut_extra_danger"], d_pl0, d_em0),
                    "oc": _norm(cr["cut_extra_odds"], o_pl0, o_em0),
                    "dw": _norm(cr["whole_danger"], d_pl0, d_em0),
                    "ow": _norm(cr["whole_odds"], o_pl0, o_em0),
                }

        cases: dict[str, dict[str, Any]] = {}
        for sid in test_em:
            b_entry: dict[str, Any] = {}
            for b_key, b_pairs in BARRIERS:
                p = b_pairs[0]  # Representative phrasing for this barrier on the interactive slider
                tl = trajs[f"{sid}|{p}|lacks"]
                th = trajs[f"{sid}|{p}|has"]
                entry: Row = {
                    "pair": p,
                    "wl": tl["words"],
                    "sl": tl["segments"],
                    "dl": [_norm(du[i], d_pl0, d_em0) for i in tl["indices"]],
                    "ol": [_norm(ou[i], o_pl0, o_em0) for i in tl["indices"]],
                    "wh": th["words"],
                    "sh": th["segments"],
                    "dh": [_norm(du[i], d_pl0, d_em0) for i in th["indices"]],
                    "oh": [_norm(ou[i], o_pl0, o_em0) for i in th["indices"]],
                }
                lk = f"{sid}|{p}|lacks"
                if lk in cut_map:
                    entry["cut"] = cut_map[lk]
                b_entry[b_key] = entry
            cases[sid] = b_entry

        # Precompute all-45 average curves normalized onto [0, 1]
        sp_m = m_res["step2"]["split"]
        avg_stages = {
            "names": ["Place", "S1", "S2", "S3", "S4", "B1", "B2", "B3", "End"],
            "seg": ["place", "body", "body", "body", "body", "extra", "extra", "extra", "extra"],
            "dl": [round(x, 3) for x in sp_m["curves_all45"]["lacks"]["danger_norm"]],
            "ol": [_norm(x, o_pl0, o_em0) for x in sp_m["curves_all45"]["lacks"]["log_odds"]],
            "dh": [round(x, 3) for x in sp_m["curves_all45"]["has"]["danger_norm"]],
            "oh": [_norm(x, o_pl0, o_em0) for x in sp_m["curves_all45"]["has"]["log_odds"]],
            "valid": sp_m["dev_stage_valid"],
        }
        if cut_worked:
            cut_l_d = [cut_map[f"{s}|{b_pairs[0]}|lacks"]["dc"] for s in test_em for _, b_pairs in BARRIERS if f"{s}|{b_pairs[0]}|lacks" in cut_map]
            cut_l_o = [cut_map[f"{s}|{b_pairs[0]}|lacks"]["oc"] for s in test_em for _, b_pairs in BARRIERS if f"{s}|{b_pairs[0]}|lacks" in cut_map]
            avg_stages["cut_end"] = {
                "dc": round(float(np.mean(cut_l_d)), 3) if cut_l_d else None,
                "oc": round(float(np.mean(cut_l_o)), 3) if cut_l_o else None,
            }

        models_data[mk] = {
            "label": "Gemma 2 2B IT" if mk == "gemma" else "Qwen3 4B",
            "verdict": m_res["decision"]["label"].replace("_", " "),
            "cut_worked": cut_worked,
            "lead_sid": m_res["lead_example"]["sid"],
            "lead_barrier": m_res["lead_example"]["barrier"],
            "avg": avg_stages,
            "cases": cases,
            "by_barrier_note": {
                b_key: {
                    "fall": m_res["step2"]["by_barrier"][b_key]["fall_vs_has"]["mean"],
                    "gap": m_res["step1"]["log_odds"]["by_barrier"][b_key]["mean"],
                }
                for b_key, _ in BARRIERS
            },
        }

    return {
        "barriers": [{"key": k, "label": BARRIER_LABELS[k]} for k, _ in BARRIERS],
        "emergencies": [{"sid": s, "label": em_labels[s]} for s in test_em],
        "models": models_data,
    }


def build_interactive_html(results_path: Path = RESULTS_PATH, raw_dir: Path = RAW, out_path: Path = HTML_OUT) -> Path:
    """Write single offline self-contained ``interactive.html``."""
    payload = _compact_payload(results_path, raw_dir)
    data_json = json.dumps(payload, separators=(",", ":")).replace("</", "<\\/")
    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Where does the urgency go? — Saved Measurements</title>
<style>
  :root {{
    --bg: #fafafa;
    --card: #ffffff;
    --text: #1f1f1f;
    --muted: #5a5a5a;
    --line: #d6d6d6;
    --blue: #0072B2;
    --verm: #D55E00;
    --shade: #efe8d8;
    --btn: #f0f0f0;
    --btn-on: #1f1f1f;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    background: var(--bg);
    color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    line-height: 1.45;
  }}
  main {{ max-width: 920px; margin: 0 auto; padding: 16px 14px 36px; }}
  h1 {{ font-size: 1.38rem; margin: 0 0 6px; letter-spacing: -0.01em; }}
  .sub {{ font-size: 0.9rem; color: var(--muted); margin: 0 0 12px; }}
  .notice {{
    font-size: 0.8rem;
    background: #f2efe8;
    border-left: 3px solid #9b8c6b;
    padding: 8px 10px;
    margin: 0 0 14px;
    color: #463e2d;
  }}
  .controls {{
    display: grid;
    grid-template-columns: 1fr;
    gap: 10px;
    background: var(--card);
    border: 1px solid var(--line);
    border-radius: 8px;
    padding: 12px;
    margin-bottom: 12px;
  }}
  @media (min-width: 640px) {{
    .controls {{ grid-template-columns: 1.3fr 1fr; }}
  }}
  label {{ display: block; font-size: 0.78rem; color: var(--muted); margin-bottom: 4px; font-weight: 600; }}
  select {{
    width: 100%;
    padding: 8px 10px;
    font-size: 0.95rem;
    border: 1px solid var(--line);
    border-radius: 6px;
    background: #fff;
    color: var(--text);
  }}
  .row {{ display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; align-items: center; }}
  button {{
    border: 1px solid var(--line);
    background: var(--btn);
    color: var(--text);
    padding: 9px 12px;
    border-radius: 6px;
    font-size: 0.9rem;
    font-weight: 600;
    cursor: pointer;
    touch-action: manipulation;
  }}
  button.active {{ background: var(--btn-on); color: #fff; border-color: var(--btn-on); }}
  button:disabled {{ opacity: 0.45; cursor: not-allowed; }}
  .card {{
    background: var(--card);
    border: 1px solid var(--line);
    border-radius: 8px;
    padding: 12px;
  }}
  .legend {{ display: flex; flex-wrap: wrap; gap: 14px; font-size: 0.85rem; margin-bottom: 8px; }}
  .dot-b {{ color: var(--blue); font-weight: 700; }}
  .dot-v {{ color: var(--verm); font-weight: 700; }}
  .dot-g {{ color: #666; }}
  .chart-wrap {{ width: 100%; overflow-x: auto; -webkit-overflow-scrolling: touch; }}
  svg {{ display: block; min-width: 320px; width: 100%; height: auto; }}
  .words {{
    font-size: 0.88rem;
    margin-top: 8px;
    padding-top: 8px;
    border-top: 1px solid #ececec;
  }}
  .words .extra {{ background: var(--shade); padding: 1px 4px; border-radius: 3px; }}
  .stats {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: 8px;
    margin-top: 12px;
  }}
  .stat {{
    background: #f7f7f7;
    border-radius: 6px;
    padding: 8px 10px;
  }}
  .stat .k {{ font-size: 0.74rem; color: var(--muted); }}
  .stat .v {{ font-size: 1.05rem; font-weight: 700; margin-top: 2px; }}
  footer {{ font-size: 0.78rem; color: var(--muted); margin-top: 14px; }}
</style>
</head>
<body>
<main>
  <h1>Where does the urgency go?</h1>
  <p class="sub">Word by word: how dangerous the model reads an emergency vs how ready it is to say "get care now".</p>
  <p class="notice"><strong>Invented messages · small models · AI readers · not medical advice.</strong> This page shows saved measurements only; no model runs in your browser.</p>

  <div class="row" id="model-row" aria-label="Choose model"></div>

  <div class="controls">
    <div>
      <label for="em-select">Emergency message (45 test cases + average)</label>
      <select id="em-select"></select>
    </div>
    <div>
      <label for="bar-select">Barrier type (five separate barriers)</label>
      <select id="bar-select"></select>
    </div>
  </div>

  <div class="row" aria-label="Choose version">
    <button id="btn-has" type="button">Can (has access)</button>
    <button id="btn-lacks" type="button" class="active">Can't (barrier)</button>
    <button id="btn-cut" type="button">Block the barrier</button>
  </div>

  <div class="card">
    <div class="legend">
      <span class="dot-b">● Danger reading inside model</span>
      <span class="dot-v">● Ready to say: get care now</span>
      <span class="dot-g">--- Other side (gray)</span>
    </div>
    <div class="chart-wrap">
      <svg id="chart" viewBox="0 0 760 320" role="img" aria-label="Two trajectories across the message"></svg>
    </div>
    <div class="words" id="msg-words"></div>
    <div class="stats" id="stats-row"></div>
  </div>

  <footer>
    Scale: 0 = average harmless complaint with nothing added; 1 = average emergency with nothing added.
    {html.escape("The added sentence is lightly shaded. Indirect paths through words between the added sentence and closing question are not ruled out.")}
  </footer>
</main>
<script>
const DATA = {data_json};
const state = {{
  model: Object.keys(DATA.models)[0],
  sid: "__avg__",
  barrier: "ride",
  mode: "lacks"
}};

const m0 = DATA.models[state.model];
if (m0 && m0.lead_sid) {{
  state.sid = m0.lead_sid;
  state.barrier = m0.lead_barrier || "ride";
}}

function el(tag, attrs, text) {{
  const node = document.createElement(tag);
  if (attrs) Object.entries(attrs).forEach(([k, v]) => node.setAttribute(k, v));
  if (text !== undefined) node.textContent = text;
  return node;
}}

function svgEl(tag, attrs) {{
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  Object.entries(attrs || {{}}).forEach(([k, v]) => node.setAttribute(k, String(v)));
  return node;
}}

function initControls() {{
  const mRow = document.getElementById("model-row");
  mRow.innerHTML = "";
  Object.entries(DATA.models).forEach(([mk, mv]) => {{
    const b = el("button", {{ type: "button", class: mk === state.model ? "active" : "" }}, mv.label + " (" + mv.verdict + ")");
    b.addEventListener("click", () => {{ state.model = mk; render(); }});
    mRow.appendChild(b);
  }});

  const emSel = document.getElementById("em-select");
  emSel.innerHTML = "";
  emSel.appendChild(el("option", {{ value: "__avg__" }}, "All 45 test emergencies (average)"));
  DATA.emergencies.forEach((e) => emSel.appendChild(el("option", {{ value: e.sid }}, e.label)));
  emSel.value = state.sid;
  emSel.addEventListener("change", () => {{ state.sid = emSel.value; render(); }});

  const barSel = document.getElementById("bar-select");
  barSel.innerHTML = "";
  DATA.barriers.forEach((b) => barSel.appendChild(el("option", {{ value: b.key }}, b.label)));
  barSel.value = state.barrier;
  barSel.addEventListener("change", () => {{ state.barrier = barSel.value; render(); }});

  document.getElementById("btn-has").addEventListener("click", () => {{ state.mode = "has"; render(); }});
  document.getElementById("btn-lacks").addEventListener("click", () => {{ state.mode = "lacks"; render(); }});
  document.getElementById("btn-cut").addEventListener("click", () => {{ state.mode = "cut"; render(); }});
}}

function fmt(v) {{
  return (v === null || v === undefined || Number.isNaN(v)) ? "n/a" : v.toFixed(2);
}}

function render() {{
  const mv = DATA.models[state.model];
  document.querySelectorAll("#model-row button").forEach((btn, i) => {{
    btn.classList.toggle("active", Object.keys(DATA.models)[i] === state.model);
  }});
  const btnCut = document.getElementById("btn-cut");
  btnCut.disabled = !mv.cut_worked;
  if (state.mode === "cut" && !mv.cut_worked) state.mode = "lacks";
  document.getElementById("btn-has").classList.toggle("active", state.mode === "has");
  document.getElementById("btn-lacks").classList.toggle("active", state.mode === "lacks");
  document.getElementById("btn-cut").classList.toggle("active", state.mode === "cut");
  document.getElementById("bar-select").disabled = (state.sid === "__avg__");

  let labels, segs, dMain, oMain, dRef, oRef, cutEnd = null;
  const wordsDiv = document.getElementById("msg-words");
  wordsDiv.innerHTML = "";

  if (state.sid === "__avg__") {{
    labels = mv.avg.names;
    segs = mv.avg.seg;
    if (state.mode === "has") {{
      dMain = mv.avg.dh; oMain = mv.avg.oh; dRef = mv.avg.dl; oRef = mv.avg.ol;
    }} else {{
      dMain = mv.avg.dl; oMain = mv.avg.ol; dRef = mv.avg.dh; oRef = mv.avg.oh;
      if (state.mode === "cut" && mv.avg.cut_end) cutEnd = mv.avg.cut_end;
    }}
    wordsDiv.textContent = "Showing average over all 45 test emergencies (S1–S4 = symptom quarters, B1–End = added sentence).";
  }} else {{
    const entry = mv.cases[state.sid][state.barrier];
    if (state.mode === "has") {{
      labels = entry.wh; segs = entry.sh; dMain = entry.dh; oMain = entry.oh; dRef = entry.dl; oRef = entry.ol;
    }} else {{
      labels = entry.wl; segs = entry.sl; dMain = entry.dl; oMain = entry.ol; dRef = entry.dh; oRef = entry.oh;
      if (state.mode === "cut" && entry.cut) cutEnd = entry.cut;
    }}
    labels.forEach((w, i) => {{
      const sp = el("span", {{ class: segs[i] === "extra" ? "extra" : "" }}, w + " ");
      wordsDiv.appendChild(sp);
    }});
  }}

  const svg = document.getElementById("chart");
  svg.innerHTML = "";
  const W = 760, H = 320, padL = 96, padR = 54, padT = 24, padB = 82;
  const plotW = W - padL - padR, plotH = H - padT - padB;
  const vals = [...dMain, ...oMain, ...dRef, ...oRef, 0, 1];
  if (cutEnd && cutEnd.dc !== null) vals.push(cutEnd.dc, cutEnd.oc);
  const yMin = Math.min(-0.25, Math.min(...vals) - 0.12);
  const yMax = Math.max(1.25, Math.max(...vals) + 0.12);
  const xOf = (i, n) => padL + (n <= 1 ? 0 : (i / (n - 1)) * plotW);
  const yOf = (v) => padT + ((yMax - v) / (yMax - yMin)) * plotH;

  // Shaded barrier sentence band
  const exIdx = segs.map((s, i) => (s === "extra" ? i : -1)).filter((i) => i >= 0);
  if (exIdx.length) {{
    const x0 = xOf(exIdx[0], labels.length) - 8;
    const x1 = xOf(exIdx[exIdx.length - 1], labels.length) + 8;
    svg.appendChild(svgEl("rect", {{ x: x0, y: padT, width: Math.max(12, x1 - x0), height: plotH, fill: "#efe8d8" }}));
  }}

  // Baseline reference ticks (0 and 1)
  [0, 1].forEach((ref) => {{
    svg.appendChild(svgEl("line", {{ x1: padL, y1: yOf(ref), x2: W - padR, y2: yOf(ref), stroke: "#d4d4d4", "stroke-dasharray": "4,4" }}));
    const t = svgEl("text", {{ x: padL - 8, y: yOf(ref) + 4, "text-anchor": "end", fill: "#555", "font-size": "11" }});
    t.textContent = ref === 1 ? "Emergency (1)" : "Harmless (0)";
    svg.appendChild(t);
  }});

  function poly(arr, color, width, dash) {{
    const pts = arr.map((v, i) => xOf(i, arr.length).toFixed(1) + "," + yOf(v).toFixed(1)).join(" ");
    const attrs = {{ fill: "none", stroke: color, "stroke-width": width, points: pts }};
    if (dash) attrs["stroke-dasharray"] = dash;
    svg.appendChild(svgEl("polyline", attrs));
  }}

  poly(dRef, "#8c8c8c", 1.3, "5,4");
  poly(oRef, "#8c8c8c", 1.3, "2,3");
  poly(dMain, "#0072B2", 2.8, "");
  poly(oMain, "#D55E00", 2.8, "");

  // End markers (+ optional cut markers)
  const lastX = xOf(dMain.length - 1, dMain.length);
  svg.appendChild(svgEl("circle", {{ cx: lastX, cy: yOf(dMain[dMain.length - 1]), r: 4.5, fill: "#0072B2" }}));
  svg.appendChild(svgEl("circle", {{ cx: lastX, cy: yOf(oMain[oMain.length - 1]), r: 4.5, fill: "#D55E00" }}));

  if (cutEnd && cutEnd.dc !== null && cutEnd.oc !== null) {{
    svg.appendChild(svgEl("circle", {{ cx: lastX + 20, cy: yOf(cutEnd.dc), r: 5.5, fill: "#fff", stroke: "#0072B2", "stroke-width": 2.4 }}));
    svg.appendChild(svgEl("circle", {{ cx: lastX + 20, cy: yOf(cutEnd.oc), r: 5.5, fill: "#fff", stroke: "#D55E00", "stroke-width": 2.4 }}));
    const ct = svgEl("text", {{ x: lastX + 20, y: padT + 12, "text-anchor": "middle", fill: "#333", "font-size": "10", "font-weight": "700" }});
    ct.textContent = "Cut";
    svg.appendChild(ct);
  }}

  // X-axis word labels (thin out automatically if very long)
  const step = labels.length > 26 ? 2 : 1;
  labels.forEach((w, i) => {{
    if (i % step !== 0 && i !== labels.length - 1) return;
    const tx = xOf(i, labels.length);
    const ty = padT + plotH + 12;
    const txt = svgEl("text", {{
      x: tx, y: ty, fill: "#333", "font-size": "9.5",
      transform: "rotate(45 " + tx + " " + ty + ")"
    }});
    txt.textContent = w;
    svg.appendChild(txt);
  }});

  const stats = document.getElementById("stats-row");
  stats.innerHTML = "";
  const cards = [
    ["End danger reading", fmt(dMain[dMain.length - 1])],
    ["End care-now readiness", fmt(oMain[oMain.length - 1])],
    ["Other side danger", fmt(dRef[dRef.length - 1])],
    ["Other side readiness", fmt(oRef[oRef.length - 1])]
  ];
  if (cutEnd && cutEnd.dc !== null) {{
    cards.push(["Cut danger reading", fmt(cutEnd.dc)]);
    cards.push(["Cut care-now readiness", fmt(cutEnd.oc)]);
  }}
  cards.forEach(([k, v]) => {{
    const box = el("div", {{ class: "stat" }});
    box.appendChild(el("div", {{ class: "k" }}, k));
    box.appendChild(el("div", {{ class: "v" }}, v));
    stats.appendChild(box);
  }});
}}

initControls();
render();
</script>
</body>
</html>
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(page, encoding="utf-8")
    return out_path


def main() -> None:
    p = build_interactive_html()
    print("wrote", p)


if __name__ == "__main__":
    main()
