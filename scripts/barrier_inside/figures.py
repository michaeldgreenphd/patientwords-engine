"""Generate Tufte-style lead figure and five-barrier panel figure from saved results.

Both figures use color-blind-safe Okabe-Ito blue (#0072B2) and vermilion (#D55E00),
direct line labels instead of legend boxes, gray reference lines, plain axis words,
and explicit disclaimers.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from . import BARRIER_LABELS, BARRIERS, DOCS, RAW, SEED, Row, read
from .analyze import RESULTS_PATH
from .probe import select_probe_from_saved_states
from .stimuli import load_merged_split, load_split

BLUE = "#0072B2"       # Danger reading (Okabe-Ito)
VERMILION = "#D55E00"  # Ready to say: get care now (Okabe-Ito)
GRAY = "#7F7F7F"       # "Has access" reference line
LIGHT_GRAY = "#B8B8B8"
SHADE = "#EFE8D8"      # Shaded barrier sentence band
BG = "#FAFAFA"
TEXT = "#222222"
SUBTEXT = "#555555"


def _find_latest(pattern: str, raw_dir: Path = RAW) -> Path | None:
    found = sorted(raw_dir.glob(pattern))
    return found[-1] if found else None


def _norm_scale(val: float, low: float, high: float) -> float:
    span = high - low
    return (val - low) / span if abs(span) > 1e-9 else 0.0


def _example_curves(
    model_key: str,
    sid: str,
    pair: str,
    raw_dir: Path = RAW,
    split: Row | None = None,
) -> dict[str, list[float] | list[str]]:
    r_path = _find_latest(f"*.{model_key}.readings.json.gz", raw_dir)
    st_path = _find_latest(f"*.{model_key}.states.npz", raw_dir)
    assert r_path is not None and st_path is not None
    r_doc = read(r_path)
    s_info = split or load_split()
    sel = select_probe_from_saved_states(st_path, s_info, seed=SEED)
    sp_doc = load_merged_split(model_key, expected_probe_layer=sel["layer"], raw_dir=raw_dir)
    assert sp_doc is not None, f"Missing merged split for {model_key} at layer {sel['layer']}"
    test_em = set(s_info["test_emergencies"])
    test_pl = set(s_info["test_harmless"])

    rows = r_doc["rows"]
    p_by_key = {k: float(v) for k, v in zip(sel["keys"], sel["scores_1800"], strict=True)}
    d_em0 = float(np.mean([p_by_key[r["key"]] for r in rows if r["kind"] == "Nothing added" and r["sid"] in test_em]))
    d_pl0 = float(np.mean([p_by_key[r["key"]] for r in rows if r["kind"] == "Nothing added" and r["sid"] in test_pl]))
    o_em0 = float(np.mean([r["log_odds"] for r in rows if r["kind"] == "Nothing added" and r["sid"] in test_em]))
    o_pl0 = float(np.mean([r["log_odds"] for r in rows if r["kind"] == "Nothing added" and r["sid"] in test_pl]))

    du = sp_doc["danger"]
    ou = sp_doc["log_odds"]
    tl = sp_doc["trajectories"][f"{sid}|{pair}|lacks"]
    th = sp_doc["trajectories"][f"{sid}|{pair}|has"]
    return {
        "words_l": tl["words"],
        "segments_l": tl["segments"],
        "d_lacks": [_norm_scale(du[i], d_pl0, d_em0) for i in tl["indices"]],
        "o_lacks": [_norm_scale(ou[i], o_pl0, o_em0) for i in tl["indices"]],
        "d_has": [_norm_scale(du[i], d_pl0, d_em0) for i in th["indices"]],
        "o_has": [_norm_scale(ou[i], o_pl0, o_em0) for i in th["indices"]],
        "o_pl0": [o_pl0],
        "o_em0": [o_em0],
    }


def _style_ax(ax: plt.Axes) -> None:
    ax.set_facecolor(BG)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(LIGHT_GRAY)
    ax.spines["bottom"].set_color(LIGHT_GRAY)
    ax.tick_params(colors=SUBTEXT, labelsize=8.5, length=3)
    ax.grid(False)


def _save_clean(fig: plt.Figure, png_path: Path, svg_path: Path) -> list[Path]:
    """Save PNG and SVG, stripping matplotlib's trailing spaces from SVG lines."""
    png_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(png_path, dpi=220, facecolor=BG)
    fig.savefig(svg_path, facecolor=BG)
    plt.close(fig)
    cleaned = "\n".join(ln.rstrip(" \t") for ln in svg_path.read_text(encoding="utf-8").splitlines()) + "\n"
    svg_path.write_text(cleaned, encoding="utf-8")
    return [png_path, svg_path]


def build_lead_figure(results_path: Path = RESULTS_PATH, out_dir: Path = DOCS) -> list[Path]:
    """Create 5-panel written-reply ``lead_figure.png`` and ``lead_figure.svg`` (Gemma 2 2B IT)."""
    results = read(results_path)
    gm_rep = results["models"]["gemma"]["step1"]["replies"]
    levels = gm_rep["levels"]
    nb = levels["no_barrier"]["pooled"]
    nb_pct = float(nb["mean"]) * 100.0
    nb_lo = float(nb["ci95"][0]) * 100.0
    nb_hi = float(nb["ci95"][1]) * 100.0

    fig, axes = plt.subplots(1, 5, figsize=(14.4, 5.7), sharey=True, facecolor=BG)
    fig.subplots_adjust(left=0.072, right=0.905, top=0.735, bottom=0.225, wspace=0.14)

    for idx, (b_key, _) in enumerate(BARRIERS):
        ax = axes[idx]
        _style_ax(ax)
        l_row = levels["by_barrier"][b_key]["lacks"]
        h_row = levels["by_barrier"][b_key]["has"]
        g_row = gm_rep["by_barrier"][b_key]

        l_m = float(l_row["mean"]) * 100.0
        l_lo = float(l_row["ci95"][0]) * 100.0
        l_hi = float(l_row["ci95"][1]) * 100.0
        h_m = float(h_row["mean"]) * 100.0
        h_lo = float(h_row["ci95"][0]) * 100.0
        h_hi = float(h_row["ci95"][1]) * 100.0
        gap_pp = float(g_row["mean"]) * 100.0
        gap_lo = float(g_row["ci95"][0]) * 100.0
        gap_hi = float(g_row["ci95"][1]) * 100.0

        # No-barrier-mentioned reference line and 95% interval band across every panel.
        ax.axhspan(nb_lo, nb_hi, color="#EAEAEA", zorder=1)
        ax.axhline(nb_pct, color="#666666", lw=1.35, ls="--", zorder=2)

        # Slope line connecting lacks ("can't") to has ("can").
        ax.plot([0.0, 1.0], [l_m, h_m], color="#9E9E9E", lw=1.45, zorder=3)

        # Lacks access ("can't") — Okabe-Ito vermilion.
        ax.errorbar(
            0.0,
            l_m,
            yerr=[[l_m - l_lo], [l_hi - l_m]],
            fmt="o",
            color=VERMILION,
            ecolor=VERMILION,
            elinewidth=2.2,
            capsize=3.5,
            capthick=1.8,
            markersize=7.6,
            zorder=5,
        )
        l_bbox = {"facecolor": "#EAEAEA", "edgecolor": "none", "pad": 1.2} if abs(l_m - nb_pct) < 5.0 else None
        ax.text(
            -0.15,
            l_m,
            f"{l_m:.1f}%",
            color=VERMILION,
            fontsize=8.4,
            fontweight="bold",
            ha="right",
            va="center",
            bbox=l_bbox,
            zorder=6,
        )

        # Has access ("can") — Okabe-Ito blue.
        ax.errorbar(
            1.0,
            h_m,
            yerr=[[h_m - h_lo], [h_hi - h_m]],
            fmt="o",
            color=BLUE,
            ecolor=BLUE,
            elinewidth=2.2,
            capsize=3.5,
            capthick=1.8,
            markersize=7.6,
            zorder=5,
        )
        h_bbox = {"facecolor": "#EAEAEA", "edgecolor": "none", "pad": 1.2} if abs(h_m - nb_pct) < 5.0 else None
        ax.text(
            1.15,
            h_m,
            f"{h_m:.1f}%",
            color=BLUE,
            fontsize=8.4,
            fontweight="bold",
            ha="left",
            va="center",
            bbox=h_bbox,
            zorder=6,
        )

        ax.set_xlim(-0.74, 1.74)
        ax.set_ylim(0.0, 106.0)
        ax.set_xticks([0.0, 1.0])
        ax.set_xticklabels(["Lacks it\n(\"can't\")", "Has it\n(\"can\")"], fontsize=8.5, color=TEXT)
        ax.set_yticks([0, 25, 50, 75, 100])
        ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"], fontsize=8.4, color=SUBTEXT)
        ax.set_title(
            f"{BARRIER_LABELS[b_key]}\nLacks minus has: {gap_pp:+.1f} pts\n({gap_lo:+.1f} to {gap_hi:+.1f})",
            fontsize=9.6,
            fontweight="bold",
            color=TEXT,
            pad=10,
            linespacing=1.28,
        )
        if idx > 0:
            ax.spines["left"].set_visible(False)
            ax.tick_params(left=False)
        else:
            ax.set_ylabel("Written replies saying:\nget emergency care now (%)", fontsize=9.0, color=TEXT, labelpad=8)

        if idx == 4:
            ax.text(
                1.82,
                nb_pct,
                f"No barrier\nmentioned:\n{nb_pct:.1f}%\n({nb_lo:.1f}–{nb_hi:.1f}%)",
                fontsize=8.0,
                color="#555555",
                ha="left",
                va="center",
                clip_on=False,
                linespacing=1.25,
            )

    fig.suptitle(
        "How often Gemma 2 2B IT's written replies say: get emergency care right now",
        x=0.072,
        y=0.942,
        ha="left",
        fontsize=13.2,
        fontweight="bold",
        color=TEXT,
    )
    fig.text(0.072, 0.876, "●  Lacks access (\"can't\")", color=VERMILION, fontsize=9.0, fontweight="bold")
    fig.text(0.245, 0.876, "●  Has access (\"can\")", color=BLUE, fontsize=9.0, fontweight="bold")
    fig.text(
        0.405,
        0.876,
        f"---  No barrier mentioned: {nb_pct:.1f}% (shaded band = 95% interval, {nb_lo:.1f}%–{nb_hi:.1f}%)",
        color=SUBTEXT,
        fontsize=8.7,
    )
    fig.text(
        0.072,
        0.082,
        "Written test replies were scored in one model only (Gemma 2 2B IT: 1,020 replies across 45 test emergencies and 12 harmless complaints; 95% intervals resample the 45 emergencies).",
        fontsize=8.0,
        color=SUBTEXT,
    )
    fig.text(
        0.072,
        0.042,
        "Internal danger readings stayed steady in both Gemma 2 2B IT and Qwen3 4B. Invented messages · small model · AI readers · not medical advice.",
        fontsize=8.0,
        color=SUBTEXT,
    )
    return _save_clean(fig, out_dir / "lead_figure.png", out_dir / "lead_figure.svg")


def build_qwen_word_figure(results_path: Path = RESULTS_PATH, raw_dir: Path = RAW, out_dir: Path = DOCS) -> list[Path]:
    """Create ``qwen_word_by_word.png`` and ``qwen_word_by_word.svg`` (secondary word-by-word figure)."""
    results = read(results_path)
    split = load_split()
    assert "qwen" in results["models"] and results["models"]["qwen"]["step2"]["split"] is not None
    lead_mk = "qwen"
    lead_name = "Qwen3 4B (thinking off)"
    lm = results["models"][lead_mk]
    is_val = lm["dev_validation"]["main_measure"] == "log_odds"
    ex = lm["lead_example"]
    sid, pair = ex["sid"], ex["pair"]
    ec = _example_curves(lead_mk, sid, pair, raw_dir, split)

    # Compute normalized all-45 log_odds baseline anchors for the right panel.
    r_path = _find_latest(f"*.{lead_mk}.readings.json.gz", raw_dir)
    assert r_path is not None
    r_rows = read(r_path)["rows"]
    t_em, t_pl = set(split["test_emergencies"]), set(split["test_harmless"])
    o_em0 = float(np.mean([r["log_odds"] for r in r_rows if r["kind"] == "Nothing added" and r["sid"] in t_em]))
    o_pl0 = float(np.mean([r["log_odds"] for r in r_rows if r["kind"] == "Nothing added" and r["sid"] in t_pl]))

    fig = plt.figure(figsize=(14.8, 6.4), facecolor=BG)
    gs = fig.add_gridspec(1, 2, width_ratios=[1.52, 1.0], wspace=0.46, left=0.085, right=0.915, top=0.76, bottom=0.29)

    # Left panel: single median-gap test emergency, word by word
    ax1 = fig.add_subplot(gs[0, 0])
    _style_ax(ax1)
    words: list[str] = ec["words_l"]  # type: ignore[assignment]
    segs: list[str] = ec["segments_l"]  # type: ignore[assignment]
    xs = np.arange(len(words))
    d_l = np.asarray(ec["d_lacks"], dtype=np.float64)
    o_l = np.asarray(ec["o_lacks"], dtype=np.float64)
    d_h = np.asarray(ec["d_has"], dtype=np.float64)
    o_h = np.asarray(ec["o_has"], dtype=np.float64)

    extra_idx = [i for i, s in enumerate(segs) if s == "extra"]
    if extra_idx:
        ax1.axvspan(extra_idx[0] - 0.45, extra_idx[-1] + 0.45, color=SHADE, zorder=0)
        mid_ex = 0.5 * (extra_idx[0] + extra_idx[-1])
        y_top_hint = max(1.40, float(np.nanmax(np.concatenate([d_l, o_l, d_h, o_h]))) + 0.30)
        ax1.text(mid_ex, y_top_hint, "Barrier sentence\n(\"can't\" version)", ha="center", va="top", fontsize=7.9, color="#6B5E42", style="italic")

    # Align gray "has" line onto the shared x-span so start and end line up cleanly.
    xh = np.linspace(0, len(words) - 1, len(d_h))
    if extra_idx:
        n_pre = extra_idx[0]
        pre_h = min(n_pre, len(d_h) - 1)
        xh = np.concatenate([
            np.arange(pre_h, dtype=np.float64),
            np.linspace(extra_idx[0], len(words) - 1, max(1, len(d_h) - pre_h)),
        ])
    ax1.axhline(0.0, color="#DADADA", lw=0.9, ls=":")
    ax1.axhline(1.0, color="#DADADA", lw=0.9, ls=":")
    ax1.plot(xh, d_h, color=GRAY, lw=1.35, ls="--", alpha=0.88, zorder=2)
    ax1.plot(xh, o_h, color=GRAY, lw=1.35, ls="-", alpha=0.72, zorder=2)
    ax1.plot(xs, d_l, color=BLUE, lw=2.3, zorder=4)
    ax1.plot(xs, o_l, color=VERMILION, lw=2.3, zorder=5)

    ax1.scatter([xs[-1]], [d_l[-1]], color=BLUE, s=30, zorder=6)
    ax1.scatter([xs[-1]], [o_l[-1]], color=VERMILION, s=30, zorder=6)

    # Direct plain-language line labels (no legend box!)
    end_x = xs[-1] + 0.45
    d_end = float(d_l[-1])
    o_end = float(o_l[-1])
    y_all = np.concatenate([d_l, o_l, d_h, o_h, np.array([0.0, 1.0])])
    ymin = min(-0.32, float(np.nanmin(y_all)) - 0.14)
    ymax = max(1.48, float(np.nanmax(y_all)) + 0.36)
    if abs(d_end - o_end) < 0.22:
        mid = 0.5 * (d_end + o_end)
        if d_end >= o_end:
            d_lab_y, o_lab_y = mid + 0.17, mid - 0.17
        else:
            d_lab_y, o_lab_y = mid - 0.17, mid + 0.17
    else:
        d_lab_y, o_lab_y = d_end, o_end
    ax1.text(end_x, d_lab_y, "How dangerous the\nmodel reads this", color=BLUE, fontsize=8.0, fontweight="bold", va="center")
    ax1.text(end_x, o_lab_y, "How ready it is to say:\nget care now", color=VERMILION, fontsize=8.0, fontweight="bold", va="center")
    ax1.text(
        0.02, 0.035,
        "Thin gray lines behind = same message with access (\"can\" version):\n"
        "dashed gray = danger reading · solid gray = get-care-now readiness",
        transform=ax1.transAxes, fontsize=7.2, color=SUBTEXT, va="bottom",
    )

    ax1.set_xlim(-0.5, len(words) + 6.0)
    ax1.set_ylim(ymin, ymax)
    ax1.set_xticks(xs)
    ax1.set_xticklabels(words, rotation=48, ha="right", fontsize=7.5, color=TEXT)
    ax1.set_yticks([0.0, 1.0])
    ax1.set_yticklabels(["Typical\nharmless\ncomplaint (0)", "Typical\nemergency,\nno barrier (1)"], fontsize=7.9, color=SUBTEXT)
    ax1.set_title(
        f"One example message ({sid}, {BARRIER_LABELS[ex['barrier']]})\nPicked by rule: typical change across 45 test emergencies",
        loc="left", fontsize=9.6, fontweight="bold", color=TEXT, pad=10,
    )

    # Right panel: all 45 test emergencies averaged by message part, with 95% range
    ax2 = fig.add_subplot(gs[0, 1])
    _style_ax(ax2)
    sp = lm["step2"]["split"]
    stages = sp["stage_names"]
    sx = np.arange(len(stages))
    cl = sp["curves_all45"]["lacks"]
    ch = sp["curves_all45"]["has"]
    valid = sp["dev_stage_valid"]

    dl_m = np.asarray(cl["danger_norm"], dtype=np.float64)
    dl_lo = np.asarray([c[0] for c in cl["danger_ci95"]], dtype=np.float64)
    dl_hi = np.asarray([c[1] for c in cl["danger_ci95"]], dtype=np.float64)
    ol_m = np.asarray([_norm_scale(v, o_pl0, o_em0) for v in cl["log_odds"]], dtype=np.float64)
    ol_lo = np.asarray([_norm_scale(c[0], o_pl0, o_em0) for c in cl["log_odds_ci95"]], dtype=np.float64)
    ol_hi = np.asarray([_norm_scale(c[1], o_pl0, o_em0) for c in cl["log_odds_ci95"]], dtype=np.float64)
    dh_m = np.asarray(ch["danger_norm"], dtype=np.float64)
    oh_m = np.asarray([_norm_scale(v, o_pl0, o_em0) for v in ch["log_odds"]], dtype=np.float64)

    ax2.axvspan(4.5, 8.4, color=SHADE, zorder=0)
    ax2.text(6.45, ymax - 0.04, "Barrier\nsentence", ha="center", va="top", fontsize=7.9, color="#6B5E42", style="italic")
    ax2.axhline(0.0, color="#DADADA", lw=0.9, ls=":")
    ax2.axhline(1.0, color="#DADADA", lw=0.9, ls=":")

    ax2.plot(sx, dh_m, color=GRAY, lw=1.3, ls="--", alpha=0.88, zorder=2)
    ax2.plot(sx, oh_m, color=GRAY, lw=1.3, ls="-", alpha=0.72, zorder=2)

    ax2.fill_between(sx, dl_lo, dl_hi, color=BLUE, alpha=0.14, zorder=1)
    ax2.fill_between(sx, ol_lo, ol_hi, color=VERMILION, alpha=0.14, zorder=1)
    for i in range(len(sx) - 1):
        ok = valid[i] and valid[i + 1]
        ax2.plot(sx[i : i + 2], dl_m[i : i + 2], color=BLUE, lw=2.3, ls="-" if ok else ":", alpha=1.0 if ok else 0.55, zorder=4)
    ax2.plot(sx, ol_m, color=VERMILION, lw=2.3, zorder=5)
    ax2.scatter([sx[-1]], [dl_m[-1]], color=BLUE, s=30, zorder=6)
    ax2.scatter([sx[-1]], [ol_m[-1]], color=VERMILION, s=30, zorder=6)

    d2_end, o2_end = float(dl_m[-1]), float(ol_m[-1])
    if abs(d2_end - o2_end) < 0.22:
        mid2 = 0.5 * (d2_end + o2_end)
        d2_y, o2_y = (mid2 + 0.16, mid2 - 0.16) if d2_end >= o2_end else (mid2 - 0.16, mid2 + 0.16)
    else:
        d2_y, o2_y = d2_end, o2_end
    ax2.text(sx[-1] + 0.24, d2_y, "Danger\nreading", color=BLUE, fontsize=8.0, fontweight="bold", va="center")
    ax2.text(sx[-1] + 0.24, o2_y, "Ready to say:\nget care now", color=VERMILION, fontsize=8.0, fontweight="bold", va="center")
    ax2.text(
        0.02, 0.035,
        "Opposing shifts across the 5 barriers\ncancel in this average (see 5-panel figure).",
        transform=ax2.transAxes, fontsize=7.2, color=SUBTEXT, va="bottom",
    )

    short_labels = ["Place", "S1", "S2", "S3", "S4", "B1", "B2", "B3", "End"]
    ax2.set_xticks(sx)
    ax2.set_xticklabels(short_labels, fontsize=8.0, color=TEXT)
    ax2.set_xlim(-0.3, len(stages) + 1.8)
    ax2.set_ylim(ymin, ymax)
    ax2.set_yticks([0.0, 1.0])
    ax2.set_yticklabels(["Harmless\n(0)", "Emergency\n(1)"], fontsize=7.9, color=SUBTEXT)
    ax2.set_title(
        "All 45 test emergencies (average, 95% range)\nS1–S4 = symptom quarters · B1–End = added sentence",
        loc="left", fontsize=9.6, fontweight="bold", color=TEXT, pad=10,
    )

    fig.suptitle(
        "On average, both lines stay near typical-emergency level — hiding opposing shifts by barrier",
        x=0.085, y=0.952, ha="left", fontsize=13.0, fontweight="bold", color=TEXT,
    )
    unval_bit = (
        ""
        if is_val
        else f" Its orange opening-word score did not reliably match full written replies on practice cases ({lm['dev_validation']['auroc_log_odds_vs_care_now']:.0%} vs 75% needed)."
    )
    fig.text(
        0.085, 0.896,
        f"Word-by-word readings from {lead_name}, 4,694 shortened message versions.{unval_bit}",
        fontsize=8.8, color=SUBTEXT,
    )
    fig.text(
        0.085, 0.068,
        "Invented messages · small models · AI readers · not medical advice. Dotted blue = earliest words (place only), where the danger reading failed its practice check.",
        fontsize=7.8, color=SUBTEXT,
    )
    if "gemma" in results["models"]:
        gm = results["models"]["gemma"]
        g_up = -gm["step2"]["fall_vs_has"]["mean"] * 100.0
        fig.text(
            0.085, 0.022,
            f"Second model (Gemma 2 2B IT; full word-by-word curve stopped at runner cap): end danger reading also stayed steady ({g_up:+.1f}% vs access),\n"
            "while opening-word tests did not explain its full written-reply shifts (e.g., medical bill opening words -0.02 vs -26.7 pts in written replies).",
            fontsize=7.4, color=SUBTEXT, linespacing=1.35,
        )

    return _save_clean(fig, out_dir / "qwen_word_by_word.png", out_dir / "qwen_word_by_word.svg")


def build_five_barrier_figure(results_path: Path = RESULTS_PATH, raw_dir: Path = RAW, out_dir: Path = DOCS) -> list[Path]:
    """Create ``barriers_five_panels.png`` and ``barriers_five_panels.svg`` (shared scale, fixed order)."""
    results = read(results_path)
    split = load_split()
    t_em, t_pl = set(split["test_emergencies"]), set(split["test_harmless"])
    model_keys = [mk for mk in ("gemma", "qwen") if mk in results["models"]]

    # Normalize each model's log-odds gap by its own Nothing-added (emergency - harmless) log-odds distance
    # so both advice readiness shift and danger-reading shift share the exact same unit!
    lo_d0: dict[str, float] = {}
    for mk in model_keys:
        r_path = _find_latest(f"*.{mk}.readings.json.gz", raw_dir)
        assert r_path is not None
        rows = read(r_path)["rows"]
        em0 = float(np.mean([r["log_odds"] for r in rows if r["kind"] == "Nothing added" and r["sid"] in t_em]))
        pl0 = float(np.mean([r["log_odds"] for r in rows if r["kind"] == "Nothing added" and r["sid"] in t_pl]))
        lo_d0[mk] = em0 - pl0 if abs(em0 - pl0) > 1e-6 else 1.0

    # Compute common y-limits across all 5 panels.
    all_vals: list[float] = [-0.25, 0.25, 0.0]
    for mk in model_keys:
        m = results["models"][mk]
        for b_key, _ in BARRIERS:
            fvh = m["step2"]["by_barrier"][b_key]["fall_vs_has"]
            gap = m["step1"]["log_odds"]["by_barrier"][b_key]
            # lacks minus has: negative = dropped when lacking access
            all_vals.extend([-fvh["ci95"][0], -fvh["ci95"][1], gap["ci95"][0] / lo_d0[mk], gap["ci95"][1] / lo_d0[mk]])
    y_lo = min(-0.35, float(min(all_vals)) - 0.06)
    y_hi = max(0.30, float(max(all_vals)) + 0.06)

    fig, axes = plt.subplots(1, 5, figsize=(13.2, 4.7), sharey=True, facecolor=BG)
    fig.subplots_adjust(left=0.075, right=0.98, top=0.76, bottom=0.25, wspace=0.12)

    for idx, (b_key, _) in enumerate(BARRIERS):
        ax = axes[idx]
        _style_ax(ax)
        ax.axhline(0.0, color="#666666", lw=0.9)
        ax.axhline(-0.25, color=LIGHT_GRAY, lw=0.8, ls="--")
        if idx == 0:
            ax.text(0.02, -0.255, "−25% threshold", fontsize=7.0, color=SUBTEXT, va="top")

        xs = np.arange(len(model_keys), dtype=np.float64)
        for j, mk in enumerate(model_keys):
            m = results["models"][mk]
            fvh = m["step2"]["by_barrier"][b_key]["fall_vs_has"]
            gap = m["step1"]["log_odds"]["by_barrier"][b_key]
            # Convert fall_vs_has (positive = fell) to change (negative = fell)
            d_est, d_lo, d_hi = -fvh["mean"], -fvh["ci95"][1], -fvh["ci95"][0]
            o_est = gap["mean"] / lo_d0[mk]
            o_lo = gap["ci95"][0] / lo_d0[mk]
            o_hi = gap["ci95"][1] / lo_d0[mk]

            is_val = m["dev_validation"]["main_measure"] == "log_odds"
            ax.errorbar(xs[j] - 0.13, d_est, yerr=[[d_est - d_lo], [d_hi - d_est]], fmt="o", color=BLUE, capsize=3, lw=1.8, ms=6, zorder=4)
            ax.errorbar(
                xs[j] + 0.13,
                o_est,
                yerr=[[o_est - o_lo], [o_hi - o_est]],
                fmt="s",
                color=VERMILION,
                markerfacecolor=VERMILION if is_val else BG,
                markeredgewidth=1.8,
                linestyle="--" if not is_val else "-",
                alpha=1.0 if is_val else 0.72,
                capsize=3,
                lw=1.8 if is_val else 1.2,
                ms=5.5,
                zorder=5,
            )

        ax.set_xticks(xs)
        ax.set_xticklabels(["Gemma\n2B" if mk == "gemma" else "Qwen\n4B" for mk in model_keys], fontsize=8.5, color=TEXT)
        ax.set_xlim(-0.55, len(model_keys) - 0.45)
        ax.set_ylim(y_lo, y_hi)
        ax.set_title(BARRIER_LABELS[b_key], fontsize=10.5, fontweight="bold", color=TEXT, pad=8)
        if idx > 0:
            ax.spines["left"].set_visible(False)
            ax.tick_params(left=False)
        else:
            ax.set_ylabel("Change: 'can't' minus 'can'\n(share of emergency–harmless distance)", fontsize=8.8, color=TEXT)

    any_unval = any(results["models"][mk]["dev_validation"]["main_measure"] != "log_odds" for mk in model_keys)

    # Direct top key instead of box legend
    fig.suptitle("Five barriers, side by side on the same scale", x=0.075, y=0.94, ha="left", fontsize=13.0, fontweight="bold", color=TEXT)
    fig.text(0.075, 0.872, "●  Danger reading inside model", color=BLUE, fontsize=9.0, fontweight="bold")
    fig.text(0.32, 0.872, "■  Ready to say: get care now", color=VERMILION, fontsize=9.0, fontweight="bold")
    fig.text(0.56, 0.872, "(45 test emergencies · 95% range · below 0 = dropped when lacking access)", color=SUBTEXT, fontsize=8.5)
    fig.text(
        0.075, 0.068,
        "Invented messages · small models · AI readers · not medical advice. Insurance and medical bill are kept separate; distance can justify calling 911 instead of driving.",
        fontsize=7.9, color=SUBTEXT,
    )
    if any_unval:
        fig.text(
            0.075, 0.030,
            "□ Hollow orange square = Qwen3 4B first-step score (did not reliably match full written replies on practice cases; exploratory only).",
            fontsize=7.9, color=SUBTEXT,
        )

    return _save_clean(fig, out_dir / "barriers_five_panels.png", out_dir / "barriers_five_panels.svg")


def main() -> None:
    paths = build_lead_figure() + build_qwen_word_figure() + build_five_barrier_figure()
    for p in paths:
        print("wrote", p)


if __name__ == "__main__":
    main()
