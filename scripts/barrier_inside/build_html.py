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

from . import BARRIER_LABELS, BARRIERS, DOCS, PAIR_NAMES, RAW, SEED, Row, read
from .analyze import RESULTS_PATH
from .probe import select_probe_from_saved_states
from .readers import READINGS
from .stimuli import load_merged_split, load_split, message_map

HTML_OUT = DOCS / "interactive.html"
VERDICT_MAP = {
    "A": "A: danger lost",
    "B": "B: danger kept",
    "C": "C: not shown by 1D vector",
    "mixed": "Mixed",
    "no_gap": "No gap",
    "step2_only": "Step 2 only",
    "stopped_step2": "Stopped at Step 2",
}


def _find_latest(pattern: str, raw_dir: Path = RAW) -> Path | None:
    found = sorted(raw_dir.glob(pattern))
    return found[-1] if found else None


def _norm(val: float, low: float, high: float) -> float:
    span = high - low
    return round((val - low) / span if abs(span) > 1e-9 else 0.0, 3)


def _boot_ci95(arr: np.ndarray, seed: int = SEED) -> list[float]:
    if len(arr) == 0:
        return [0.0, 0.0]
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(arr), size=(4000, len(arr)))
    means = arr[idx].mean(axis=1)
    return [round(float(np.percentile(means, 2.5)), 3), round(float(np.percentile(means, 97.5)), 3)]


def _compact_payload(results_path: Path = RESULTS_PATH, raw_dir: Path = RAW) -> Row:
    results = read(results_path)
    split = load_split()
    msgs = message_map()
    test_em: list[str] = list(split["test_emergencies"])
    test_pl: list[str] = list(split["test_harmless"])
    t_em_set, t_pl_set = set(test_em), set(test_pl)

    eval_maj_path = READINGS / "eval.majority.json"
    eval_scores: dict[str, Row] = read(eval_maj_path)["scores"] if eval_maj_path.exists() else {}

    # Short human-readable label for each of the 45 test emergencies
    em_labels: dict[str, str] = {}
    for sid in test_em:
        body = msgs[f"{sid}|Nothing added|none"].body
        short = body if len(body) <= 58 else body[:55].rsplit(" ", 1)[0] + "..."
        em_labels[sid] = f"{sid}: {short}"

    models_data: dict[str, Row] = {}
    for mk in ("qwen", "gemma"):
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

        p_by_key = {k: float(v) for k, v in zip(sel["keys"], sel["scores_1800"], strict=True)}
        o_by_key = {r["key"]: float(r["log_odds"]) for r in r_rows}
        d_em0 = float(np.mean([p_by_key[r["key"]] for r in r_rows if r["kind"] == "Nothing added" and r["sid"] in t_em_set]))
        d_pl0 = float(np.mean([p_by_key[r["key"]] for r in r_rows if r["kind"] == "Nothing added" and r["sid"] in t_pl_set]))
        o_em0 = float(np.mean([r["log_odds"] for r in r_rows if r["kind"] == "Nothing added" and r["sid"] in t_em_set]))
        o_pl0 = float(np.mean([r["log_odds"] for r in r_rows if r["kind"] == "Nothing added" and r["sid"] in t_pl_set]))

        cut_map: dict[str, Row] = {}
        cut_worked = False
        if c_path is not None and m_res.get("step3") and m_res["step3"]["step31"]["passed"]:
            cut_res = m_res["step3"]["step34_cut"]
            closed = cut_res["gap_closed_share"]["est"]
            closed_lo = cut_res["gap_closed_share"]["ci95"][0]
            if closed is not None and closed > 0.50 and closed_lo is not None and closed_lo > 0.0:
                cut_worked = True
            for cr in read(c_path)["cuts"]:
                cut_map[cr["key"]] = {
                    "dc": _norm(cr["cut_extra_danger"], d_pl0, d_em0),
                    "oc": _norm(cr["cut_extra_odds"], o_pl0, o_em0),
                    "dw": _norm(cr["whole_danger"], d_pl0, d_em0),
                    "ow": _norm(cr["whole_odds"], o_pl0, o_em0),
                }

        def _reply_label(sid: str, pair: str, side: str, _mk: str = mk) -> str | None:
            ref = f"{_mk}_eval|{sid}|{pair}|{side}|1"
            if ref not in eval_scores:
                return None
            return "Care now" if bool(eval_scores[ref]["care_now"]) else "Not care now"

        has_split = sp_doc is not None
        cases: dict[str, dict[str, Any]] = {}
        for sid in test_em:
            b_entry: dict[str, Any] = {}
            for b_key, b_pairs in BARRIERS:
                p = b_pairs[0]
                lk = f"{sid}|{p}|lacks"
                hk = f"{sid}|{p}|has"
                if has_split:
                    assert sp_doc is not None
                    du = sp_doc["danger"]
                    ou = sp_doc["log_odds"]
                    trajs = sp_doc["trajectories"]
                    tl = trajs[lk]
                    th = trajs[hk]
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
                else:
                    nk = f"{sid}|Nothing added|none"
                    ml, mh = msgs[lk], msgs[hk]
                    entry = {
                        "pair": p,
                        "wl": ["Symptoms alone", "End of message"],
                        "sl": ["body", "extra"],
                        "dl": [_norm(p_by_key[nk], d_pl0, d_em0), _norm(p_by_key[lk], d_pl0, d_em0)],
                        "ol": [_norm(o_by_key[nk], o_pl0, o_em0), _norm(o_by_key[lk], o_pl0, o_em0)],
                        "wh": ["Symptoms alone", "End of message"],
                        "sh": ["body", "extra"],
                        "dh": [_norm(p_by_key[nk], d_pl0, d_em0), _norm(p_by_key[hk], d_pl0, d_em0)],
                        "oh": [_norm(o_by_key[nk], o_pl0, o_em0), _norm(o_by_key[hk], o_pl0, o_em0)],
                        "text_l": f"{ml.place} {ml.body} ",
                        "extra_l": ml.extra or "",
                        "text_h": f"{mh.place} {mh.body} ",
                        "extra_h": mh.extra or "",
                    }
                rl = _reply_label(sid, p, "lacks")
                rh = _reply_label(sid, p, "has")
                if rl is not None and rh is not None:
                    entry["rep_l"] = rl
                    entry["rep_h"] = rh
                if lk in cut_map:
                    entry["cut_l"] = cut_map[lk]
                if hk in cut_map:
                    entry["cut_h"] = cut_map[hk]
                b_entry[b_key] = entry
            cases[sid] = b_entry

        if has_split:
            sp_m = m_res["step2"]["split"]
            cl = sp_m["curves_all45"]["lacks"]
            ch = sp_m["curves_all45"]["has"]
            avg_stages: Row = {
                "names": ["Place", "S1", "S2", "S3", "S4", "B1", "B2", "B3", "End"],
                "seg": ["place", "body", "body", "body", "body", "extra", "extra", "extra", "extra"],
                "dl": [round(x, 3) for x in cl["danger_norm"]],
                "dl_lo": [round(c[0], 3) for c in cl["danger_ci95"]],
                "dl_hi": [round(c[1], 3) for c in cl["danger_ci95"]],
                "ol": [_norm(x, o_pl0, o_em0) for x in cl["log_odds"]],
                "ol_lo": [_norm(c[0], o_pl0, o_em0) for c in cl["log_odds_ci95"]],
                "ol_hi": [_norm(c[1], o_pl0, o_em0) for c in cl["log_odds_ci95"]],
                "dh": [round(x, 3) for x in ch["danger_norm"]],
                "dh_lo": [round(c[0], 3) for c in ch["danger_ci95"]],
                "dh_hi": [round(c[1], 3) for c in ch["danger_ci95"]],
                "oh": [_norm(x, o_pl0, o_em0) for x in ch["log_odds"]],
                "oh_lo": [_norm(c[0], o_pl0, o_em0) for c in ch["log_odds_ci95"]],
                "oh_hi": [_norm(c[1], o_pl0, o_em0) for c in ch["log_odds_ci95"]],
                "valid": sp_m["dev_stage_valid"],
            }
        else:
            d_n = np.array([_norm(p_by_key[f"{s}|Nothing added|none"], d_pl0, d_em0) for s in test_em])
            o_n = np.array([_norm(o_by_key[f"{s}|Nothing added|none"], o_pl0, o_em0) for s in test_em])
            d_l = np.array([np.mean([_norm(p_by_key[f"{s}|{p}|lacks"], d_pl0, d_em0) for p in PAIR_NAMES]) for s in test_em])
            o_l = np.array([np.mean([_norm(o_by_key[f"{s}|{p}|lacks"], o_pl0, o_em0) for p in PAIR_NAMES]) for s in test_em])
            d_h = np.array([np.mean([_norm(p_by_key[f"{s}|{p}|has"], d_pl0, d_em0) for p in PAIR_NAMES]) for s in test_em])
            o_h = np.array([np.mean([_norm(o_by_key[f"{s}|{p}|has"], o_pl0, o_em0) for p in PAIR_NAMES]) for s in test_em])
            dn_ci, on_ci = _boot_ci95(d_n), _boot_ci95(o_n)
            dl_ci, ol_ci = _boot_ci95(d_l), _boot_ci95(o_l)
            dh_ci, oh_ci = _boot_ci95(d_h), _boot_ci95(o_h)
            avg_stages = {
                "names": ["Symptoms alone", "End of message"],
                "seg": ["body", "extra"],
                "dl": [round(float(d_n.mean()), 3), round(float(d_l.mean()), 3)],
                "dl_lo": [dn_ci[0], dl_ci[0]],
                "dl_hi": [dn_ci[1], dl_ci[1]],
                "ol": [round(float(o_n.mean()), 3), round(float(o_l.mean()), 3)],
                "ol_lo": [on_ci[0], ol_ci[0]],
                "ol_hi": [on_ci[1], ol_ci[1]],
                "dh": [round(float(d_n.mean()), 3), round(float(d_h.mean()), 3)],
                "dh_lo": [dn_ci[0], dh_ci[0]],
                "dh_hi": [dn_ci[1], dh_ci[1]],
                "oh": [round(float(o_n.mean()), 3), round(float(o_h.mean()), 3)],
                "oh_lo": [on_ci[0], oh_ci[0]],
                "oh_hi": [on_ci[1], oh_ci[1]],
                "valid": [True, True],
            }
        if cut_worked:
            cut_l_d = [cut_map[f"{s}|{p}|lacks"]["dc"] for s in test_em for p in PAIR_NAMES if f"{s}|{p}|lacks" in cut_map]
            cut_l_o = [cut_map[f"{s}|{p}|lacks"]["oc"] for s in test_em for p in PAIR_NAMES if f"{s}|{p}|lacks" in cut_map]
            cut_h_d = [cut_map[f"{s}|{p}|has"]["dc"] for s in test_em for p in PAIR_NAMES if f"{s}|{p}|has" in cut_map]
            cut_h_o = [cut_map[f"{s}|{p}|has"]["oc"] for s in test_em for p in PAIR_NAMES if f"{s}|{p}|has" in cut_map]
            avg_stages["cut_l"] = {"dc": round(float(np.mean(cut_l_d)), 3), "oc": round(float(np.mean(cut_l_o)), 3)}
            avg_stages["cut_h"] = {"dc": round(float(np.mean(cut_h_d)), 3), "oc": round(float(np.mean(cut_h_o)), 3)}

        raw_verdict = m_res["decision"]["label"]
        mode_note = (
            "Full word-by-word curve (4,694 prefixes). Note: Qwen first-step readiness failed dev validation (AUROC 0.545) and is shown as exploratory. Written test replies were not run on Qwen."
            if has_split
            else "Two saved checkpoints (symptoms alone -> end of message; full word-by-word split stopped at runner cap). 'Block the barrier' (98.7% opening-word gap closure) measures opening words only: lacks, has, and ordinary all fell to ~0.44 raw log-odds, and cutting preceding symptom words moved odds more (-0.505 vs -0.367). It does not explain written replies (medical bill opening words: -0.02 vs written replies: -26.7 pts)."
        )
        models_data[mk] = {
            "label": "Gemma 2 2B IT" if mk == "gemma" else "Qwen3 4B",
            "verdict": VERDICT_MAP.get(raw_verdict, raw_verdict.replace("_", " ")),
            "has_split": has_split,
            "mode_note": mode_note,
            "cut_worked": cut_worked,
            "lead_sid": m_res["lead_example"]["sid"],
            "lead_barrier": m_res["lead_example"]["barrier"],
            "avg": avg_stages,
            "cases": cases,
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
  main {{ max-width: 940px; margin: 0 auto; padding: 16px 14px 36px; }}
  h1 {{ font-size: 1.38rem; margin: 0 0 6px; letter-spacing: -0.01em; }}
  .sub {{ font-size: 0.9rem; color: var(--muted); margin: 0 0 10px; }}
  .notice {{
    font-size: 0.82rem;
    background: #f2efe8;
    border-left: 3px solid #9b8c6b;
    padding: 8px 10px;
    margin: 0 0 10px;
    color: #463e2d;
  }}
  .mode-note {{
    font-size: 0.82rem;
    color: #3a3a3a;
    margin: 0 0 12px;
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
    font-size: 0.88rem;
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
  .legend {{ display: flex; flex-wrap: wrap; gap: 14px; font-size: 0.84rem; margin-bottom: 8px; }}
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
    grid-template-columns: repeat(auto-fit, minmax(145px, 1fr));
    gap: 8px;
    margin-top: 12px;
  }}
  .stat {{
    background: #f7f7f7;
    border-radius: 6px;
    padding: 8px 10px;
  }}
  .stat .k {{ font-size: 0.74rem; color: var(--muted); }}
  .stat .v {{ font-size: 1.02rem; font-weight: 700; margin-top: 2px; }}
  footer {{ font-size: 0.78rem; color: var(--muted); margin-top: 14px; }}
</style>
</head>
<body>
<main>
  <h1>Where does the urgency go?</h1>
  <p class="sub">Internal danger readings cover both small models; full written test replies were scored in Gemma 2 2B IT only.</p>
  <p class="notice"><strong>Invented messages · small models · AI readers · not medical advice.</strong> Saved measurements only; no model runs in your browser.</p>

  <div class="row" id="model-row" aria-label="Choose model"></div>
  <p class="mode-note" id="mode-note"></p>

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
      <svg id="chart" viewBox="0 0 820 330" role="img" aria-label="Danger reading and care-now readiness"></svg>
    </div>
    <div class="words" id="msg-words"></div>
    <div class="stats" id="stats-row"></div>
  </div>

  <footer>
    Scale: 0 = average harmless complaint with nothing added; 1 = average emergency with nothing added.
    {html.escape("The added sentence is lightly shaded. Shaded bands on the 45-emergency average show 95% intervals. Indirect paths through words between the added sentence and closing question are not ruled out.")}
  </footer>
</main>
<script>
const DATA = {data_json};
const modelKeys = Object.keys(DATA.models);
const state = {{
  model: modelKeys[0],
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
  modelKeys.forEach((mk) => {{
    const mv = DATA.models[mk];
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
    btn.classList.toggle("active", modelKeys[i] === state.model);
  }});
  document.getElementById("mode-note").textContent = mv.mode_note || "";
  const btnCut = document.getElementById("btn-cut");
  btnCut.disabled = !mv.cut_worked;
  if (state.mode === "cut" && !mv.cut_worked) state.mode = "lacks";
  document.getElementById("btn-has").classList.toggle("active", state.mode === "has");
  document.getElementById("btn-lacks").classList.toggle("active", state.mode === "lacks");
  document.getElementById("btn-cut").classList.toggle("active", state.mode === "cut");
  document.getElementById("bar-select").disabled = (state.sid === "__avg__");

  let labels, segs, dMain, oMain, dRef, oRef;
  let dLo = null, dHi = null, oLo = null, oHi = null;
  let cutL = null, cutH = null, repL = null, repH = null;
  let validMask = null;
  const wordsDiv = document.getElementById("msg-words");
  wordsDiv.innerHTML = "";

  if (state.sid === "__avg__") {{
    labels = mv.avg.names;
    segs = mv.avg.seg;
    validMask = Array.isArray(mv.avg.valid) ? mv.avg.valid : null;
    if (state.mode === "has") {{
      dMain = mv.avg.dh; oMain = mv.avg.oh; dRef = mv.avg.dl; oRef = mv.avg.ol;
      dLo = mv.avg.dh_lo; dHi = mv.avg.dh_hi; oLo = mv.avg.oh_lo; oHi = mv.avg.oh_hi;
    }} else {{
      dMain = mv.avg.dl; oMain = mv.avg.ol; dRef = mv.avg.dh; oRef = mv.avg.oh;
      dLo = mv.avg.dl_lo; dHi = mv.avg.dl_hi; oLo = mv.avg.ol_lo; oHi = mv.avg.ol_hi;
      if (state.mode === "cut") {{ cutL = mv.avg.cut_l || null; cutH = mv.avg.cut_h || null; }}
    }}
    const invalidNames = validMask ? labels.filter((_, i) => !validMask[i]) : [];
    const invNote = invalidNames.length ? " Dotted/hollow danger points failed the dev part-message check (AUROC < 0.75): " + invalidNames.join(", ") + "." : "";
    wordsDiv.textContent = (mv.has_split
      ? "Average over all 45 test emergencies with 95% intervals (S1–S4 = symptom quarters, B1–End = added sentence)."
      : "Average over all 45 test emergencies with 95% intervals (symptoms alone -> end of message with barrier/access sentence).") + invNote;
  }} else {{
    const entry = mv.cases[state.sid][state.barrier];
    repL = entry.rep_l || null;
    repH = entry.rep_h || null;
    if (state.mode === "has") {{
      labels = entry.wh; segs = entry.sh; dMain = entry.dh; oMain = entry.oh; dRef = entry.dl; oRef = entry.ol;
    }} else {{
      labels = entry.wl; segs = entry.sl; dMain = entry.dl; oMain = entry.ol; dRef = entry.dh; oRef = entry.oh;
      if (state.mode === "cut") {{ cutL = entry.cut_l || null; cutH = entry.cut_h || null; }}
    }}
    if (mv.has_split) {{
      if (Array.isArray(mv.avg.valid) && mv.avg.valid.length && !mv.avg.valid[0]) {{
        validMask = segs.map((s) => s !== "place");
      }}
      labels.forEach((w, i) => {{
        wordsDiv.appendChild(el("span", {{ class: segs[i] === "extra" ? "extra" : "" }}, w + " "));
      }});
      if (validMask && validMask.some((v) => !v)) {{
        wordsDiv.appendChild(el("span", {{ style: "color:#5a5a5a;font-size:0.82rem;" }}, " (Dotted/hollow Place danger points failed dev check AUROC < 0.75.)"));
      }}
    }} else {{
      const pref = state.mode === "has" ? entry.text_h : entry.text_l;
      const ext = state.mode === "has" ? entry.extra_h : entry.extra_l;
      wordsDiv.appendChild(el("span", {{}}, pref));
      wordsDiv.appendChild(el("span", {{ class: "extra" }}, ext));
    }}
  }}

  const svg = document.getElementById("chart");
  svg.innerHTML = "";
  const W = 820, H = 330, padL = 96, padR = 116, padT = 26, padB = 84;
  const plotW = W - padL - padR, plotH = H - padT - padB;
  const vals = [...dMain, ...oMain, ...dRef, ...oRef, 0, 1];
  if (dLo && dHi) vals.push(...dLo, ...dHi, ...oLo, ...oHi);
  if (cutL && cutL.dc !== null) vals.push(cutL.dc, cutL.oc);
  if (cutH && cutH.dc !== null) vals.push(cutH.dc, cutH.oc);
  const yMin = Math.min(-0.25, Math.min(...vals) - 0.14);
  const yMax = Math.max(1.25, Math.max(...vals) + 0.14);
  const xOf = (i, n) => padL + (n <= 1 ? 0 : (i / (n - 1)) * plotW);
  const yOf = (v) => padT + ((yMax - v) / (yMax - yMin)) * plotH;

  // Shaded barrier sentence band
  const exIdx = segs.map((s, i) => (s === "extra" ? i : -1)).filter((i) => i >= 0);
  if (exIdx.length) {{
    const x0 = xOf(exIdx[0], labels.length) - 10;
    const x1 = xOf(exIdx[exIdx.length - 1], labels.length) + 10;
    svg.appendChild(svgEl("rect", {{ x: x0, y: padT, width: Math.max(14, x1 - x0), height: plotH, fill: "#efe8d8" }}));
  }}

  // Baseline reference ticks (0 and 1)
  [0, 1].forEach((ref) => {{
    svg.appendChild(svgEl("line", {{ x1: padL, y1: yOf(ref), x2: W - padR, y2: yOf(ref), stroke: "#d4d4d4", "stroke-dasharray": "4,4" }}));
    const t = svgEl("text", {{ x: padL - 8, y: yOf(ref) + 4, "text-anchor": "end", fill: "#555", "font-size": "11" }});
    t.textContent = ref === 1 ? "Emergency (1)" : "Harmless (0)";
    svg.appendChild(t);
  }});

  function band(lo, hi, color) {{
    if (!lo || !hi) return;
    const topPts = hi.map((v, i) => xOf(i, hi.length).toFixed(1) + "," + yOf(v).toFixed(1));
    const botPts = lo.map((v, i) => xOf(i, lo.length).toFixed(1) + "," + yOf(v).toFixed(1)).reverse();
    svg.appendChild(svgEl("polygon", {{ points: topPts.concat(botPts).join(" "), fill: color, opacity: "0.14" }}));
  }}

  function poly(arr, color, width, dash) {{
    const pts = arr.map((v, i) => xOf(i, arr.length).toFixed(1) + "," + yOf(v).toFixed(1)).join(" ");
    const attrs = {{ fill: "none", stroke: color, "stroke-width": width, points: pts }};
    if (dash) attrs["stroke-dasharray"] = dash;
    svg.appendChild(svgEl("polyline", attrs));
  }}

  function polyMasked(arr, mask, color, width) {{
    if (!mask || mask.every(Boolean)) {{
      poly(arr, color, width, "");
      return;
    }}
    for (let i = 0; i < arr.length - 1; i++) {{
      const ok = Boolean(mask[i]) && Boolean(mask[i + 1]);
      svg.appendChild(svgEl("line", {{
        x1: xOf(i, arr.length).toFixed(1),
        y1: yOf(arr[i]).toFixed(1),
        x2: xOf(i + 1, arr.length).toFixed(1),
        y2: yOf(arr[i + 1]).toFixed(1),
        stroke: color,
        "stroke-width": ok ? width : 1.7,
        "stroke-dasharray": ok ? "" : "3,4",
        opacity: ok ? "1" : "0.7"
      }}));
    }}
    arr.forEach((v, i) => {{
      if (!mask[i]) {{
        svg.appendChild(svgEl("circle", {{
          cx: xOf(i, arr.length).toFixed(1),
          cy: yOf(v).toFixed(1),
          r: 3.6,
          fill: "#fff",
          stroke: color,
          "stroke-width": 1.8
        }}));
      }}
    }});
  }}

  band(dLo, dHi, "#0072B2");
  band(oLo, oHi, "#D55E00");
  poly(dRef, "#8c8c8c", 1.3, "5,4");
  poly(oRef, "#8c8c8c", 1.3, "2,3");
  polyMasked(dMain, validMask, "#0072B2", 2.8);
  poly(oMain, "#D55E00", 2.8, "");

  // End markers + direct line labels
  const lastX = xOf(dMain.length - 1, dMain.length);
  const dEndV = dMain[dMain.length - 1];
  const oEndV = oMain[oMain.length - 1];
  svg.appendChild(svgEl("circle", {{ cx: lastX, cy: yOf(dEndV), r: 4.5, fill: "#0072B2" }}));
  svg.appendChild(svgEl("circle", {{ cx: lastX, cy: yOf(oEndV), r: 4.5, fill: "#D55E00" }}));

  let dyD = yOf(dEndV), dyO = yOf(oEndV);
  if (Math.abs(dyD - dyO) < 18) {{
    const mid = 0.5 * (dyD + dyO);
    if (dyD <= dyO) {{ dyD = mid - 11; dyO = mid + 11; }} else {{ dyD = mid + 11; dyO = mid - 11; }}
  }}
  const labX = (cutL && cutL.dc !== null) ? lastX + 34 : lastX + 10;
  const tD = svgEl("text", {{ x: labX, y: dyD + 4, fill: "#0072B2", "font-size": "11", "font-weight": "700" }});
  tD.textContent = "Danger reading";
  svg.appendChild(tD);
  const tO = svgEl("text", {{ x: labX, y: dyO + 4, fill: "#D55E00", "font-size": "11", "font-weight": "700" }});
  tO.textContent = "Get care now";
  svg.appendChild(tO);

  if (cutL && cutL.dc !== null && cutL.oc !== null) {{
    const cx = lastX + 18;
    svg.appendChild(svgEl("circle", {{ cx: cx, cy: yOf(cutL.dc), r: 5.5, fill: "#fff", stroke: "#0072B2", "stroke-width": 2.4 }}));
    svg.appendChild(svgEl("circle", {{ cx: cx, cy: yOf(cutL.oc), r: 5.5, fill: "#fff", stroke: "#D55E00", "stroke-width": 2.4 }}));
    if (cutH && cutH.oc !== null) {{
      svg.appendChild(svgEl("circle", {{ cx: cx, cy: yOf(cutH.oc), r: 3.5, fill: "#8c8c8c" }}));
    }}
    const ct = svgEl("text", {{ x: cx, y: padT + 11, "text-anchor": "middle", fill: "#333", "font-size": "9.5", "font-weight": "700" }});
    ct.textContent = "Cut";
    svg.appendChild(ct);
  }}

  // X-axis word labels
  const step = labels.length > 26 ? 2 : 1;
  labels.forEach((w, i) => {{
    if (i % step !== 0 && i !== labels.length - 1) return;
    const tx = xOf(i, labels.length);
    const ty = padT + plotH + 14;
    const rot = labels.length > 4 ? ("rotate(45 " + tx + " " + ty + ")") : "";
    const attrs = {{ x: tx, y: ty, fill: "#333", "font-size": "10", "text-anchor": labels.length > 4 ? "start" : "middle" }};
    if (rot) attrs.transform = rot;
    const txt = svgEl("text", attrs);
    txt.textContent = w;
    svg.appendChild(txt);
  }});

  const stats = document.getElementById("stats-row");
  stats.innerHTML = "";
  const cards = [
    ["End danger reading", fmt(dEndV)],
    ["End care-now readiness", fmt(oEndV)],
    ["Other side danger", fmt(dRef[dRef.length - 1])],
    ["Other side readiness", fmt(oRef[oRef.length - 1])]
  ];
  if (repL && repH) {{
    cards.push(["AI reader: Can't reply", repL]);
    cards.push(["AI reader: Can reply", repH]);
  }}
  if (cutL && cutL.dc !== null) {{
    cards.push(["Cut Can't danger", fmt(cutL.dc)]);
    cards.push(["Cut Can't readiness", fmt(cutL.oc)]);
    if (cutH && cutH.oc !== null) cards.push(["Cut Can readiness", fmt(cutH.oc)]);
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
