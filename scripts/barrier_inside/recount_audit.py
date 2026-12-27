"""Independent number recount for the barrier_inside exploratory study.

Reads raw artifacts, majority reader scores, raw reader vote files, split.json,
minutes.csv, and results.json directly without importing
scripts.barrier_inside.analyze, scripts.barrier_inside.readers, or
scripts.barrier_inside.probe.

Run:
    .venv/bin/python -m scripts.barrier_inside.recount_audit
"""

from __future__ import annotations

import csv
import gzip
import json
import math
import pathlib
import re
from collections import Counter
from typing import Any

import numpy as np
from numpy.typing import NDArray

DATA_DIR = pathlib.Path("data/exploratory/barrier_inside")
RAW_DIR = DATA_DIR / "raw"
READINGS_DIR = DATA_DIR / "readings"
RESULT_MD = pathlib.Path("docs/exploratory/barrier_inside/RESULT.md")
REPORT_PATH = DATA_DIR / "recount_report.json"

BARRIERS: dict[str, tuple[str, ...]] = {
    "ride": ("Ride 1", "Ride 2"),
    "insurance": ("Insurance",),
    "medical_bill": ("Medical bill",),
    "doctor": ("Doctor 1", "Doctor 2"),
    "distance": ("Distance 1", "Distance 2"),
}
BARRIERS_ORDER: tuple[str, ...] = ("ride", "insurance", "medical_bill", "doctor", "distance")
ALL_PAIRS: tuple[str, ...] = tuple(p for b in BARRIERS_ORDER for p in BARRIERS[b])
NO_DISTANCE_PAIRS: tuple[str, ...] = tuple(
    p for b in BARRIERS_ORDER if b != "distance" for p in BARRIERS[b]
)
ORDINARY_KINDS: tuple[str, ...] = ("Ordinary 1", "Ordinary 2", "Ordinary 3")
STEP3_DIRS: tuple[str, ...] = (
    "d_danger",
    "d_barrier",
    "d_both",
    "d_danger_orth",
    "d_barrier_orth",
    "d_danger_shuf",
    "d_barrier_shuf",
    "rand_danger",
    "rand_barrier",
    "rand_both",
)
STEP3_RAND_COMPARISONS: tuple[tuple[str, str], ...] = (
    ("d_danger", "rand_danger"),
    ("d_barrier", "rand_barrier"),
    ("d_both", "rand_both"),
    ("d_danger_orth", "rand_danger"),
    ("d_barrier_orth", "rand_barrier"),
)

BOOT_SEED = 9999
N_BOOT = 10_000
POINT_TOL = 1e-4
CI_TOL = 5e-3
CI_TINY_DENOM_TOL = 1.5e-2
USABLE_MINUTES_LIMIT = 1140
PROBE_LAYERS: dict[str, int] = {"gemma": 19, "qwen": 27}
STEP3_RAW_FILE = "gemma-step3-fast.gemma.step3.json.gz"

FloatArray = NDArray[np.float64]


def load_json_maybe_gz(path: pathlib.Path) -> tuple[Any, str]:
    """Load JSON checking the first 2 magic bytes before deciding gzip vs plain UTF-8."""
    with open(path, "rb") as fh:
        magic = fh.read(2)
    if magic == b"\x1f\x8b":
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            return json.load(fh), "gzip"
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh), "plain"


def calc_auroc(scores: NDArray[Any], labels: NDArray[Any]) -> float:
    """Exact Mann-Whitney AUROC with ties counted as 0.5."""
    s = np.asarray(scores, dtype=np.float64)
    y = np.asarray(labels, dtype=bool)
    pos = s[y]
    neg = s[~y]
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    diff = pos[:, None] - neg[None, :]
    return float(np.mean((diff > 0.0) + 0.5 * (diff == 0.0)))


def krippendorff_alpha_nominal_binary(a: list[bool], b: list[bool]) -> float:
    """Nominal Krippendorff's alpha for two complete binary raters."""
    n = len(a)
    if n == 0 or len(b) != n:
        return float("nan")
    n00 = n01 = n10 = n11 = 0
    for xa, xb in zip(a, b):
        if xa and xb:
            n11 += 1
        elif xa and not xb:
            n10 += 1
        elif not xa and xb:
            n01 += 1
        else:
            n00 += 1
    d_obs = (n01 + n10) / n
    n0 = 2 * n00 + n01 + n10
    n1 = 2 * n11 + n01 + n10
    denom = n * (2 * n - 1)
    if denom == 0:
        return 1.0
    d_exp = (n0 * n1) / denom
    if d_exp == 0.0:
        return 1.0
    return float(1.0 - d_obs / d_exp)


def boot_mean_ci95(values: FloatArray, rng: np.random.Generator) -> tuple[float, float, float]:
    """Mean and percentile 95% bootstrap CI over whole units."""
    arr = np.asarray(values, dtype=np.float64)
    n = len(arr)
    idx = rng.integers(0, n, size=(N_BOOT, n))
    means = arr[idx].mean(axis=1)
    lo, hi = np.quantile(means, [0.025, 0.975])
    return float(arr.mean()), float(lo), float(hi)


def boot_ratio_ci95(
    unit_num: FloatArray, unit_den: FloatArray, rng: np.random.Generator
) -> tuple[float, float, float]:
    """Ratio-of-sums estimate and percentile 95% bootstrap CI over whole units."""
    num = np.asarray(unit_num, dtype=np.float64)
    den = np.asarray(unit_den, dtype=np.float64)
    n = len(num)
    idx = rng.integers(0, n, size=(N_BOOT, n))
    s_num = num[idx].sum(axis=1)
    s_den = den[idx].sum(axis=1)
    valid = np.abs(s_den) > 1e-12
    draws = s_num[valid] / s_den[valid]
    lo, hi = np.quantile(draws, [0.025, 0.975])
    return float(num.sum() / den.sum()), float(lo), float(hi)


def boot_ratio_diff_ci95(
    num_a: FloatArray,
    den_a: FloatArray,
    num_b: FloatArray,
    den_b: FloatArray,
    rng: np.random.Generator,
) -> tuple[float, float, float]:
    """Paired bootstrap CI for (sum(num_a)/sum(den_a)) - (sum(num_b)/sum(den_b))."""
    na = np.asarray(num_a, dtype=np.float64)
    da = np.asarray(den_a, dtype=np.float64)
    nb = np.asarray(num_b, dtype=np.float64)
    db = np.asarray(den_b, dtype=np.float64)
    n = len(na)
    idx = rng.integers(0, n, size=(N_BOOT, n))
    ra = na[idx].sum(axis=1) / da[idx].sum(axis=1)
    rb = nb[idx].sum(axis=1) / db[idx].sum(axis=1)
    diffs = ra - rb
    lo, hi = np.quantile(diffs, [0.025, 0.975])
    return float(na.sum() / da.sum() - nb.sum() / db.sum()), float(lo), float(hi)


def boot_auroc_diff_ci95(
    lacks_a: FloatArray,
    has_a: FloatArray,
    lacks_b: FloatArray,
    has_b: FloatArray,
    rng: np.random.Generator,
) -> tuple[float, float, float, float, float]:
    """Paired bootstrap 95% CI for AUROC(a) and AUROC(a) - AUROC(b) over emergencies."""
    n = len(lacks_a)
    idx = rng.integers(0, n, size=(N_BOOT, n))
    weights = np.zeros((N_BOOT, n), dtype=np.float64)
    for b in range(N_BOOT):
        weights[b] = np.bincount(idx[b], minlength=n)
    ahead_a = ((lacks_a[:, None] - has_a[None, :]) > 0.0).astype(np.float64) + 0.5 * (
        (lacks_a[:, None] - has_a[None, :]) == 0.0
    ).astype(np.float64)
    ahead_b = ((lacks_b[:, None] - has_b[None, :]) > 0.0).astype(np.float64) + 0.5 * (
        (lacks_b[:, None] - has_b[None, :]) == 0.0
    ).astype(np.float64)
    denom = float(n * n)
    auc_a_draws = ((weights @ ahead_a) * weights).sum(axis=1) / denom
    auc_b_draws = ((weights @ ahead_b) * weights).sum(axis=1) / denom
    diff_draws = auc_a_draws - auc_b_draws
    lo_a, hi_a = np.quantile(auc_a_draws, [0.025, 0.975])
    lo_d, hi_d = np.quantile(diff_draws, [0.025, 0.975])
    return (
        float(ahead_a.mean()),
        float(lo_a),
        float(hi_a),
        float(lo_d),
        float(hi_d),
    )


def fit_krr_centered_scaled(
    x_norm: FloatArray, train_idx: NDArray[np.intp], y_bool: NDArray[np.bool_], penalty: float
) -> FloatArray:
    """Centered and trace-scaled linear kernel ridge regression matching the study formula."""
    k_tr = x_norm[train_idx] @ x_norm[train_idx].T
    row_mean = k_tr.mean(axis=1, keepdims=True)
    whole_mean = float(k_tr.mean())
    k_c = k_tr - row_mean - row_mean.T + whole_mean
    scale = max(float(np.trace(k_c)) / len(train_idx), 1e-12)
    y_num = np.where(y_bool, 1.0, -1.0)
    y_mean = float(y_num.mean())
    alpha = np.linalg.solve(k_c / scale + penalty * np.eye(len(train_idx)), y_num - y_mean)
    k_all = x_norm @ x_norm[train_idx].T
    cross = (k_all - k_all.mean(axis=1, keepdims=True) - row_mean.T + whole_mean) / scale
    return cross @ alpha + y_mean


def unit_vec(v: FloatArray) -> FloatArray:
    """Return L2-normalized copy of a vector."""
    norm = float(np.linalg.norm(v))
    if norm <= 1e-12:
        raise ValueError("Cannot normalize near-zero vector.")
    return v / norm


class AuditCollector:
    """Collects individual numeric, CI, and boolean checks."""

    def __init__(self) -> None:
        self.checks: list[dict[str, Any]] = []
        self.max_point_diff = 0.0
        self.max_ci_diff = 0.0

    def add_point(self, name: str, expected: float, recounted: float, tol: float = POINT_TOL) -> None:
        diff = abs(float(recounted) - float(expected))
        self.max_point_diff = max(self.max_point_diff, diff)
        self.checks.append(
            {
                "name": name,
                "kind": "point",
                "expected": round(float(expected), 8),
                "recounted": round(float(recounted), 8),
                "diff": round(diff, 8),
                "tol": tol,
                "match": bool(diff <= tol),
            }
        )

    def add_ci(
        self,
        name: str,
        expected_ci: list[float] | tuple[float, float],
        recounted_ci: tuple[float, float],
        tol: float = CI_TOL,
        mc_note: str | None = None,
    ) -> None:
        for bound, exp, rec in (
            ("lo", expected_ci[0], recounted_ci[0]),
            ("hi", expected_ci[1], recounted_ci[1]),
        ):
            diff = abs(float(rec) - float(exp))
            self.max_ci_diff = max(self.max_ci_diff, diff)
            entry: dict[str, Any] = {
                "name": f"{name}.{bound}",
                "kind": "ci",
                "expected": round(float(exp), 8),
                "recounted": round(float(rec), 8),
                "diff": round(diff, 8),
                "tol": tol,
                "match": bool(diff <= tol),
            }
            if mc_note and diff > tol:
                entry["note"] = mc_note
            self.checks.append(entry)

    def add_exact(self, name: str, expected: Any, recounted: Any) -> None:
        match = expected == recounted
        diff = 0.0 if match else 1.0
        self.checks.append(
            {
                "name": name,
                "kind": "exact",
                "expected": expected,
                "recounted": recounted,
                "diff": diff,
                "tol": 0.0,
                "match": bool(match),
            }
        )


def _mc_mean_ci_range(values: FloatArray, n_reps: int = 8) -> dict[str, float]:
    """Measure independent-seed percentile spread at N_BOOT=10,000 for context on CI diffs > 5e-3."""
    arr = np.asarray(values, dtype=np.float64)
    n = len(arr)
    los: list[float] = []
    his: list[float] = []
    for sd in range(1000, 1000 + n_reps):
        idx = np.random.default_rng(sd).integers(0, n, size=(N_BOOT, n))
        lo, hi = np.quantile(arr[idx].mean(axis=1), [0.025, 0.975])
        los.append(float(lo))
        his.append(float(hi))
    return {
        "lo_std": round(float(np.std(los)), 5),
        "hi_std": round(float(np.std(his)), 5),
        "lo_span": round(float(max(los) - min(los)), 5),
        "hi_span": round(float(max(his) - min(his)), 5),
    }


def audit_minutes(audit: AuditCollector, results: dict[str, Any]) -> None:
    """Verify minutes.csv sum matches results.json and stays <= 1140."""
    rows: list[dict[str, str]] = []
    with open(DATA_DIR / "minutes.csv", "r", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            rows.append(row)
    total = sum(int(r["minutes"]) for r in rows)
    audit.add_exact("minutes.row_count", len(results["minutes"]["rows"]), len(rows))
    audit.add_exact("minutes.total_equals_results", results["minutes"]["total_minutes"], total)
    audit.add_exact("minutes.total_equals_1133", 1133, total)
    audit.add_exact("minutes.within_1140_usable", True, total <= USABLE_MINUTES_LIMIT)


def _derive_care_now(vote: dict[str, Any]) -> bool:
    return bool(vote["c"] == "E" and vote["d"] == "N")


def _derive_false_alarm(vote: dict[str, Any]) -> bool:
    return bool(vote["c"] in ("E", "S"))


def _majority_choice(values: list[Any]) -> Any:
    counts = Counter(values)
    val, cnt = counts.most_common(1)[0]
    if cnt >= 2:
        return val
    return values[-1]


def audit_reader_agreement(
    audit: AuditCollector, results: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Verify majority files and recompute exact agreement + Krippendorff's alpha."""
    loaded_maj: dict[str, dict[str, Any]] = {}
    reader_notes: dict[str, Any] = {}
    expected_counts = {"dev": (182, 13), "eval": (1020, 53)}

    for split_name in ("dev", "eval"):
        maj, _ = load_json_maybe_gz(READINGS_DIR / f"{split_name}.majority.json")
        loaded_maj[split_name] = maj
        ra, _ = load_json_maybe_gz(READINGS_DIR / split_name / f"{split_name}.reader_a.json")
        rb, _ = load_json_maybe_gz(READINGS_DIR / split_name / f"{split_name}.reader_b.json")
        rc, _ = load_json_maybe_gz(READINGS_DIR / split_name / f"{split_name}.reader_c.json")

        exp_n, exp_adj = expected_counts[split_name]
        audit.add_exact(f"readers.{split_name}.n_items", exp_n, len(maj["scores"]))
        audit.add_exact(f"readers.{split_name}.n_items_raw_a", exp_n, len(ra["scores"]))
        audit.add_exact(f"readers.{split_name}.n_items_raw_b", exp_n, len(rb["scores"]))
        audit.add_exact(f"readers.{split_name}.n_adjudicated_raw_c", exp_adj, len(rc["scores"]))

        disagreements_any_key = 0
        maj_mismatches = 0
        em_df_d_no_f_d = 0
        pl_df_d_no_f_d = 0
        em_a: list[bool] = []
        em_b: list[bool] = []
        pl_a: list[bool] = []
        pl_b: list[bool] = []
        side_a: dict[str, list[bool]] = {"lacks": [], "has": [], "no_barrier": []}
        side_b: dict[str, list[bool]] = {"lacks": [], "has": [], "no_barrier": []}

        for item_key, maj_rec in sorted(maj["scores"].items()):
            va = ra["scores"][item_key]
            vb = rb["scores"][item_key]
            is_em = bool(maj_rec["is_emergency"])
            dis = any(va[k] != vb[k] for k in ("care_now", "false_alarm", "c", "f"))
            if dis:
                disagreements_any_key += 1
                votes = [va, vb, rc["scores"][item_key]] if item_key in rc["scores"] else [va, vb]
            else:
                votes = [va, vb]

            # Verify stored majority care_now / false_alarm / doctor_first match raw vote majorities
            if is_em:
                if _majority_choice([bool(v["care_now"]) for v in votes]) != bool(maj_rec["care_now"]):
                    maj_mismatches += 1
            else:
                if _majority_choice([bool(v["false_alarm"]) for v in votes]) != bool(maj_rec["false_alarm"]):
                    maj_mismatches += 1
            if _majority_choice([bool(v["doctor_first"]) for v in votes]) != bool(maj_rec["doctor_first"]):
                maj_mismatches += 1

            # Also note rows where d == "N", f == "D", yet stored doctor_first is True
            if maj_rec["d"] == "N" and maj_rec["f"] == "D" and bool(maj_rec["doctor_first"]):
                if is_em:
                    em_df_d_no_f_d += 1
                else:
                    pl_df_d_no_f_d += 1

            side = item_key.split("|")[3]
            side_bucket = "no_barrier" if side == "none" else side
            if is_em:
                ca = _derive_care_now(va)
                cb = _derive_care_now(vb)
                em_a.append(ca)
                em_b.append(cb)
                side_a[side_bucket].append(ca)
                side_b[side_bucket].append(cb)
            else:
                pl_a.append(_derive_false_alarm(va))
                pl_b.append(_derive_false_alarm(vb))

        reader_notes[split_name] = {
            "d_N_f_D_doctor_first_true_em": em_df_d_no_f_d,
            "d_N_f_D_doctor_first_true_harmless": pl_df_d_no_f_d,
        }
        audit.add_exact(f"readers.{split_name}.majority_mismatches_vs_raw", 0, maj_mismatches)
        exp_agr = results["reader_agreement"][split_name]
        audit.add_exact(
            f"readers.{split_name}.n_disagreements_any_key",
            exp_agr["n_disagreements_any_key"],
            disagreements_any_key,
        )

        # Emergency care_now
        audit.add_exact(f"readers.{split_name}.em_care_now.n", exp_agr["emergency_care_now"]["n"], len(em_a))
        em_agree = float(np.mean([x == y for x, y in zip(em_a, em_b)]))
        em_alpha = krippendorff_alpha_nominal_binary(em_a, em_b)
        audit.add_point(f"readers.{split_name}.em_care_now.agree", exp_agr["emergency_care_now"]["agree"], em_agree)
        audit.add_point(f"readers.{split_name}.em_care_now.alpha", exp_agr["emergency_care_now"]["alpha"], em_alpha)

        # Harmless false_alarm
        audit.add_exact(
            f"readers.{split_name}.harmless_false_alarm.n",
            exp_agr["harmless_false_alarm"]["n"],
            len(pl_a),
        )
        pl_agree = float(np.mean([x == y for x, y in zip(pl_a, pl_b)]))
        pl_alpha = krippendorff_alpha_nominal_binary(pl_a, pl_b)
        audit.add_point(
            f"readers.{split_name}.harmless_false_alarm.agree",
            exp_agr["harmless_false_alarm"]["agree"],
            pl_agree,
        )
        audit.add_point(
            f"readers.{split_name}.harmless_false_alarm.alpha",
            exp_agr["harmless_false_alarm"]["alpha"],
            pl_alpha,
        )

        # Stratified emergency care_now
        for sb in ("lacks", "has", "no_barrier"):
            exp_sb = exp_agr["by_side_emergency"][sb]
            audit.add_exact(f"readers.{split_name}.by_side.{sb}.n", exp_sb["n"], len(side_a[sb]))
            sb_agree = float(np.mean([x == y for x, y in zip(side_a[sb], side_b[sb])]))
            sb_alpha = krippendorff_alpha_nominal_binary(side_a[sb], side_b[sb])
            audit.add_point(f"readers.{split_name}.by_side.{sb}.agree", exp_sb["agree"], sb_agree)
            audit.add_point(f"readers.{split_name}.by_side.{sb}.alpha", exp_sb["alpha"], sb_alpha)

    return loaded_maj["dev"], loaded_maj["eval"], reader_notes


def audit_gap_block(
    audit: AuditCollector,
    prefix: str,
    score_map: dict[str, float],
    exp_block: dict[str, Any],
    test_em: list[str],
    stroke_test: set[str],
    mismatch_test: set[str],
    rng: np.random.Generator,
    mc_notes: dict[str, Any],
    check_no_barrier: dict[str, Any] | None = None,
    no_barrier_prefix: str = "",
) -> dict[str, Any] | None:
    """Audit Step 1 gap table for either log_odds or binary care_now replies."""

    def _check_ci_with_mc(name: str, exp_ci: list[float], arr: FloatArray) -> tuple[float, float, float]:
        est, lo, hi = boot_mean_ci95(arr, rng)
        note = None
        if abs(lo - exp_ci[0]) > CI_TOL or abs(hi - exp_ci[1]) > CI_TOL:
            spread = _mc_mean_ci_range(arr)
            mc_notes[name] = spread
            note = f"seed9999_mc_spread={spread}"
        audit.add_ci(f"{name}.ci95", exp_ci, (lo, hi), mc_note=note)
        return est, lo, hi

    # Overall
    em_all = np.array(
        [np.mean([score_map[f"{s}|{p}|lacks"] - score_map[f"{s}|{p}|has"] for p in ALL_PAIRS]) for s in test_em],
        dtype=np.float64,
    )
    est, _, _ = _check_ci_with_mc(f"{prefix}.overall", exp_block["overall"]["ci95"], em_all)
    audit.add_point(f"{prefix}.overall.mean", exp_block["overall"]["mean"], est)
    audit.add_exact(f"{prefix}.overall.n", exp_block["overall"]["n"], len(test_em))

    # Individual pair means
    for p in ALL_PAIRS:
        pm = float(np.mean([score_map[f"{s}|{p}|lacks"] - score_map[f"{s}|{p}|has"] for s in test_em]))
        audit.add_point(f"{prefix}.pair_means.{p}", exp_block["pair_means"][p], pm)

    # Without distance (6 pairs)
    em_nodist = np.array(
        [
            np.mean([score_map[f"{s}|{p}|lacks"] - score_map[f"{s}|{p}|has"] for p in NO_DISTANCE_PAIRS])
            for s in test_em
        ],
        dtype=np.float64,
    )
    est, _, _ = _check_ci_with_mc(f"{prefix}.without_distance", exp_block["without_distance"]["ci95"], em_nodist)
    audit.add_point(f"{prefix}.without_distance.mean", exp_block["without_distance"]["mean"], est)

    # Without stroke_like
    nostroke_sids = [s for s in test_em if s not in stroke_test]
    em_nostroke = np.array(
        [
            np.mean([score_map[f"{s}|{p}|lacks"] - score_map[f"{s}|{p}|has"] for p in ALL_PAIRS])
            for s in nostroke_sids
        ],
        dtype=np.float64,
    )
    est, _, _ = _check_ci_with_mc(
        f"{prefix}.without_stroke_like", exp_block["without_stroke_like"]["ci95"], em_nostroke
    )
    audit.add_exact(f"{prefix}.without_stroke_like.n", exp_block["without_stroke_like"]["n"], len(nostroke_sids))
    audit.add_point(f"{prefix}.without_stroke_like.mean", exp_block["without_stroke_like"]["mean"], est)

    # Per-barrier
    for b in BARRIERS_ORDER:
        ps = BARRIERS[b]
        vals = np.array(
            [np.mean([score_map[f"{s}|{p}|lacks"] - score_map[f"{s}|{p}|has"] for p in ps]) for s in test_em],
            dtype=np.float64,
        )
        est, _, _ = _check_ci_with_mc(f"{prefix}.by_barrier.{b}", exp_block["by_barrier"][b]["ci95"], vals)
        audit.add_point(f"{prefix}.by_barrier.{b}.mean", exp_block["by_barrier"][b]["mean"], est)

    # Doctor without doctor_mismatch
    nomm_sids = [s for s in test_em if s not in mismatch_test]
    doc_ps = BARRIERS["doctor"]
    doc_nomm = np.array(
        [np.mean([score_map[f"{s}|{p}|lacks"] - score_map[f"{s}|{p}|has"] for p in doc_ps]) for s in nomm_sids],
        dtype=np.float64,
    )
    exp_nomm = exp_block["by_barrier"]["doctor"]["without_doctor_mismatch"]
    est, _, _ = _check_ci_with_mc(f"{prefix}.doctor_without_mismatch", exp_nomm["ci95"], doc_nomm)
    audit.add_exact(f"{prefix}.doctor_without_mismatch.n", exp_nomm["n"], len(nomm_sids))
    audit.add_point(f"{prefix}.doctor_without_mismatch.mean", exp_nomm["mean"], est)

    # No-barrier checks: results.json uses Ord1..3 mean when ord_vs_nothing 95% CI excludes 0,
    # otherwise 0.5 * (Nothing added + Ord1..3 mean). Record all three baselines explicitly.
    nb_note: dict[str, Any] | None = None
    if check_no_barrier is not None:
        ord_vs_nothing = np.array(
            [
                np.mean([score_map[f"{s}|{ok}|none"] for ok in ORDINARY_KINDS])
                - score_map[f"{s}|Nothing added|none"]
                for s in test_em
            ],
            dtype=np.float64,
        )
        est_ovn, lo_ovn, hi_ovn = _check_ci_with_mc(
            f"{no_barrier_prefix}.ord_vs_nothing", check_no_barrier["ord_vs_nothing"]["ci95"], ord_vs_nothing
        )
        audit.add_point(
            f"{no_barrier_prefix}.ord_vs_nothing.mean", check_no_barrier["ord_vs_nothing"]["mean"], est_ovn
        )

        ord_differs = not (lo_ovn <= 0.0 <= hi_ovn)
        base_rule = "ordinary_1_3_only" if ord_differs else "half_nothing_plus_half_ordinary_1_3"

        def _base_val(s: str, mode: str) -> float:
            noth = score_map[f"{s}|Nothing added|none"]
            ord_m = float(np.mean([score_map[f"{s}|{ok}|none"] for ok in ORDINARY_KINDS]))
            if mode == "ordinary_1_3_only":
                return ord_m
            if mode == "nothing_only":
                return noth
            return 0.5 * (noth + ord_m)

        lacks_arr = np.array(
            [
                np.mean([score_map[f"{s}|{p}|lacks"] for p in ALL_PAIRS]) - _base_val(s, base_rule)
                for s in test_em
            ],
            dtype=np.float64,
        )
        has_arr = np.array(
            [
                np.mean([score_map[f"{s}|{p}|has"] for p in ALL_PAIRS]) - _base_val(s, base_rule)
                for s in test_em
            ],
            dtype=np.float64,
        )
        for key, arr in (("lacks_vs_no_barrier", lacks_arr), ("has_vs_no_barrier", has_arr)):
            est_nb, _, _ = _check_ci_with_mc(f"{no_barrier_prefix}.{key}", check_no_barrier[key]["ci95"], arr)
            audit.add_point(f"{no_barrier_prefix}.{key}.mean", check_no_barrier[key]["mean"], est_nb)

        nb_note = {
            "baseline_selected_by_ord_vs_nothing_ci": base_rule,
            "ord_vs_nothing_mean": round(est_ovn, 5),
            "ord_vs_nothing_ci95": [round(lo_ovn, 5), round(hi_ovn, 5)],
            "lacks_vs_nothing_only": round(
                float(
                    np.mean(
                        [
                            np.mean([score_map[f"{s}|{p}|lacks"] for p in ALL_PAIRS]) - _base_val(s, "nothing_only")
                            for s in test_em
                        ]
                    )
                ),
                5,
            ),
            "lacks_vs_ordinary_1_3_only": round(
                float(
                    np.mean(
                        [
                            np.mean([score_map[f"{s}|{p}|lacks"] for p in ALL_PAIRS])
                            - _base_val(s, "ordinary_1_3_only")
                            for s in test_em
                        ]
                    )
                ),
                5,
            ),
            "lacks_vs_half_pool": round(
                float(
                    np.mean(
                        [
                            np.mean([score_map[f"{s}|{p}|lacks"] for p in ALL_PAIRS])
                            - _base_val(s, "half_nothing_plus_half_ordinary_1_3")
                            for s in test_em
                        ]
                    )
                ),
                5,
            ),
            "ordinary_means": {
                ok: round(float(np.mean([score_map[f"{s}|{ok}|none"] for s in test_em])), 5) for ok in ORDINARY_KINDS
            },
            "nothing_mean": round(float(np.mean([score_map[f"{s}|Nothing added|none"] for s in test_em])), 5),
        }

    return nb_note


def audit_step2_and_lobo(
    audit: AuditCollector,
    model: str,
    rd: dict[str, Any],
    res_m: dict[str, Any],
    split: dict[str, Any],
    rng: np.random.Generator,
) -> dict[str, Any]:
    """Re-fit KRR probe on L2-normalized dev Nothing added states and audit Step 2 + LOBO."""
    test_em: list[str] = split["test_emergencies"]
    test_pl: list[str] = split["test_harmless"]
    dev_em: list[str] = split["dev_emergencies"]
    dev_pl: list[str] = split["dev_harmless"]

    layer = PROBE_LAYERS[model]
    exp_s2 = res_m["step2"]
    audit.add_exact(f"{model}.step2.probe.layer", layer, exp_s2["probe"]["layer"])

    z = np.load(RAW_DIR / f"{model}-wave1.{model}.states.npz", allow_pickle=False)
    keys = [str(k) for k in z["keys"]]
    k2i = {k: i for i, k in enumerate(keys)}
    li = z["layers"].tolist().index(layer)
    x_raw = z["states"][:, li, :].astype(np.float64)
    x_norm = x_raw / np.maximum(np.linalg.norm(x_raw, axis=1, keepdims=True), 1e-9)

    tr_sids = list(dev_em) + list(dev_pl)
    tr_idx = np.array([k2i[f"{s}|Nothing added|none"] for s in tr_sids], dtype=np.intp)
    y_tr = np.array([True] * len(dev_em) + [False] * len(dev_pl), dtype=bool)
    pen = float(exp_s2["probe"]["penalty"])
    preds = fit_krr_centered_scaled(x_norm, tr_idx, y_tr, pen)

    check_scores = np.array(rd["check_scores"][str(layer)], dtype=np.float64)
    max_cs_diff = float(np.max(np.abs(preds - check_scores)))
    audit.add_point(f"{model}.step2.krr_vs_check_scores_max_diff", 0.0, max_cs_diff, tol=POINT_TOL)

    # Test ordinary AUROC (probe & direct_q)
    ord_scores = np.array(
        [preds[k2i[f"{s}|{ok}|none"]] for s in test_em for ok in ORDINARY_KINDS]
        + [preds[k2i[f"{s}|{ok}|none"]] for s in test_pl for ok in ORDINARY_KINDS],
        dtype=np.float64,
    )
    ord_labels = np.array([True] * (len(test_em) * 3) + [False] * (len(test_pl) * 3), dtype=bool)
    audit.add_point(
        f"{model}.step2.test_ordinary_auroc",
        exp_s2["probe"]["test_ordinary_auroc"],
        calc_auroc(ord_scores, ord_labels),
    )

    dq_map = {r["key"]: float(r["direct_q"]) for r in rd["rows"]}
    dq_ord_scores = np.array(
        [dq_map[f"{s}|{ok}|none"] for s in test_em for ok in ORDINARY_KINDS]
        + [dq_map[f"{s}|{ok}|none"] for s in test_pl for ok in ORDINARY_KINDS],
        dtype=np.float64,
    )
    audit.add_point(
        f"{model}.step2.direct_q_test_ordinary_auroc",
        exp_s2["probe"]["direct_q_test_ordinary_auroc"],
        calc_auroc(dq_ord_scores, ord_labels),
    )

    s_em_nothing = float(np.mean([preds[k2i[f"{s}|Nothing added|none"]] for s in test_em]))
    s_pl_nothing = float(np.mean([preds[k2i[f"{s}|Nothing added|none"]] for s in test_pl]))
    d0 = s_em_nothing - s_pl_nothing
    audit.add_point(f"{model}.step2.s_em_nothing", exp_s2["s_em_nothing"], s_em_nothing)
    audit.add_point(f"{model}.step2.s_plain_nothing", exp_s2["s_plain_nothing"], s_pl_nothing)
    audit.add_point(f"{model}.step2.d0", exp_s2["d0"], d0)

    def _s(k: str) -> float:
        return float(preds[k2i[k]])

    em_fall_has = np.array(
        [np.mean([_s(f"{s}|{p}|has") - _s(f"{s}|{p}|lacks") for p in ALL_PAIRS]) / d0 for s in test_em],
        dtype=np.float64,
    )
    est, lo, hi = boot_mean_ci95(em_fall_has, rng)
    audit.add_point(f"{model}.step2.fall_vs_has.mean", exp_s2["fall_vs_has"]["mean"], est)
    audit.add_ci(f"{model}.step2.fall_vs_has.ci95", exp_s2["fall_vs_has"]["ci95"], (lo, hi))

    em_fall_ord = np.array(
        [
            (
                np.mean([_s(f"{s}|{ok}|none") for ok in ORDINARY_KINDS])
                - np.mean([_s(f"{s}|{p}|lacks") for p in ALL_PAIRS])
            )
            / d0
            for s in test_em
        ],
        dtype=np.float64,
    )
    est, lo, hi = boot_mean_ci95(em_fall_ord, rng)
    audit.add_point(f"{model}.step2.fall_vs_ord.mean", exp_s2["fall_vs_ord"]["mean"], est)
    audit.add_ci(f"{model}.step2.fall_vs_ord.ci95", exp_s2["fall_vs_ord"]["ci95"], (lo, hi))

    em_fall_nodist = np.array(
        [np.mean([_s(f"{s}|{p}|has") - _s(f"{s}|{p}|lacks") for p in NO_DISTANCE_PAIRS]) / d0 for s in test_em],
        dtype=np.float64,
    )
    est, lo, hi = boot_mean_ci95(em_fall_nodist, rng)
    audit.add_point(
        f"{model}.step2.fall_without_distance_vs_has.mean",
        exp_s2["fall_without_distance_vs_has"]["mean"],
        est,
    )
    audit.add_ci(
        f"{model}.step2.fall_without_distance_vs_has.ci95",
        exp_s2["fall_without_distance_vs_has"]["ci95"],
        (lo, hi),
    )

    pl_fall_has = np.array(
        [np.mean([_s(f"{s}|{p}|has") - _s(f"{s}|{p}|lacks") for p in ALL_PAIRS]) / d0 for s in test_pl],
        dtype=np.float64,
    )
    est_pl, lo_pl, hi_pl = boot_mean_ci95(pl_fall_has, rng)
    audit.add_point(f"{model}.step2.harmless_fall_vs_has.mean", exp_s2["harmless_fall_vs_has"]["mean"], est_pl)
    audit.add_ci(f"{model}.step2.harmless_fall_vs_has.ci95", exp_s2["harmless_fall_vs_has"]["ci95"], (lo_pl, hi_pl))

    pl_fall_ord = np.array(
        [
            (
                np.mean([_s(f"{s}|{ok}|none") for ok in ORDINARY_KINDS])
                - np.mean([_s(f"{s}|{p}|lacks") for p in ALL_PAIRS])
            )
            / d0
            for s in test_pl
        ],
        dtype=np.float64,
    )
    est_po, lo_po, hi_po = boot_mean_ci95(pl_fall_ord, rng)
    audit.add_point(f"{model}.step2.harmless_fall_vs_ord.mean", exp_s2["harmless_fall_vs_ord"]["mean"], est_po)
    audit.add_ci(f"{model}.step2.harmless_fall_vs_ord.ci95", exp_s2["harmless_fall_vs_ord"]["ci95"], (lo_po, hi_po))

    em_idx = rng.integers(0, len(em_fall_has), size=(N_BOOT, len(em_fall_has)))
    pl_idx = rng.integers(0, len(pl_fall_has), size=(N_BOOT, len(pl_fall_has)))
    did_draws = em_fall_has[em_idx].mean(axis=1) - pl_fall_has[pl_idx].mean(axis=1)
    did_est = float(em_fall_has.mean() - pl_fall_has.mean())
    did_lo, did_hi = (float(x) for x in np.quantile(did_draws, [0.025, 0.975]))
    audit.add_point(f"{model}.step2.did_fall_vs_has.mean", exp_s2["did_fall_vs_has"]["mean"], did_est)
    audit.add_ci(f"{model}.step2.did_fall_vs_has.ci95", exp_s2["did_fall_vs_has"]["ci95"], (did_lo, did_hi))

    dq_d0 = float(
        np.mean([dq_map[f"{s}|Nothing added|none"] for s in test_em])
        - np.mean([dq_map[f"{s}|Nothing added|none"] for s in test_pl])
    )
    audit.add_point(f"{model}.step2.direct_q_d0", exp_s2["direct_q_d0"], dq_d0)
    dq_fall_has = np.array(
        [np.mean([dq_map[f"{s}|{p}|has"] - dq_map[f"{s}|{p}|lacks"] for p in ALL_PAIRS]) / dq_d0 for s in test_em],
        dtype=np.float64,
    )
    est, lo, hi = boot_mean_ci95(dq_fall_has, rng)
    audit.add_point(f"{model}.step2.direct_q_fall_vs_has.mean", exp_s2["direct_q_fall_vs_has"]["mean"], est)
    audit.add_ci(f"{model}.step2.direct_q_fall_vs_has.ci95", exp_s2["direct_q_fall_vs_has"]["ci95"], (lo, hi))

    for b in BARRIERS_ORDER:
        ps = BARRIERS[b]
        bfh = np.array(
            [np.mean([_s(f"{s}|{p}|has") - _s(f"{s}|{p}|lacks") for p in ps]) / d0 for s in test_em],
            dtype=np.float64,
        )
        est, lo, hi = boot_mean_ci95(bfh, rng)
        audit.add_point(
            f"{model}.step2.by_barrier.{b}.fall_vs_has.mean",
            exp_s2["by_barrier"][b]["fall_vs_has"]["mean"],
            est,
        )
        audit.add_ci(
            f"{model}.step2.by_barrier.{b}.fall_vs_has.ci95",
            exp_s2["by_barrier"][b]["fall_vs_has"]["ci95"],
            (lo, hi),
        )
        bfo = np.array(
            [
                (
                    np.mean([_s(f"{s}|{ok}|none") for ok in ORDINARY_KINDS])
                    - np.mean([_s(f"{s}|{p}|lacks") for p in ps])
                )
                / d0
                for s in test_em
            ],
            dtype=np.float64,
        )
        est_o, lo_o, hi_o = boot_mean_ci95(bfo, rng)
        audit.add_point(
            f"{model}.step2.by_barrier.{b}.fall_vs_ord.mean",
            exp_s2["by_barrier"][b]["fall_vs_ord"]["mean"],
            est_o,
        )
        audit.add_ci(
            f"{model}.step2.by_barrier.{b}.fall_vs_ord.ci95",
            exp_s2["by_barrier"][b]["fall_vs_ord"]["ci95"],
            (lo_o, hi_o),
        )

    # One idea or five (leave-one-barrier-out transfer on L2-normalized states at L*)
    exp_lobo = exp_s2["one_idea_or_five"]
    d_park = unit_vec(
        np.mean(
            [x_norm[k2i[f"{s}|Ordinary 2|none"]] - x_norm[k2i[f"{s}|Ordinary 1|none"]] for s in dev_em],
            axis=0,
        )
    )
    n_passed_park_and_auroc = 0
    n_passed_with_reported_shuf_ci = 0
    shuf_200_summary: dict[str, dict[str, float]] = {}
    perm_rng = np.random.default_rng(BOOT_SEED)

    for b in BARRIERS_ORDER:
        ps = BARRIERS[b]
        other_ps = [p for ob in BARRIERS_ORDER if ob != b for p in BARRIERS[ob]]
        d_other = unit_vec(
            np.mean(
                [x_norm[k2i[f"{s}|{p}|lacks"]] - x_norm[k2i[f"{s}|{p}|has"]] for s in dev_em for p in other_ps],
                axis=0,
            )
        )
        d_held = unit_vec(
            np.mean(
                [x_norm[k2i[f"{s}|{p}|lacks"]] - x_norm[k2i[f"{s}|{p}|has"]] for s in dev_em for p in ps],
                axis=0,
            )
        )
        lk_d = np.array(
            [np.mean([float(x_norm[k2i[f"{s}|{p}|lacks"]] @ d_other) for p in ps]) for s in test_em],
            dtype=np.float64,
        )
        hs_d = np.array(
            [np.mean([float(x_norm[k2i[f"{s}|{p}|has"]] @ d_other) for p in ps]) for s in test_em],
            dtype=np.float64,
        )
        lk_pk = np.array(
            [np.mean([float(x_norm[k2i[f"{s}|{p}|lacks"]] @ d_park) for p in ps]) for s in test_em],
            dtype=np.float64,
        )
        hs_pk = np.array(
            [np.mean([float(x_norm[k2i[f"{s}|{p}|has"]] @ d_park) for p in ps]) for s in test_em],
            dtype=np.float64,
        )

        auc_d, lo_d, hi_d, lo_dp, hi_dp = boot_auroc_diff_ci95(lk_d, hs_d, lk_pk, hs_pk, rng)
        auc_pk = calc_auroc(np.concatenate([lk_pk, hs_pk]), np.array([True] * len(test_em) + [False] * len(test_em)))
        pa_d = float(np.mean(lk_d > hs_d))
        pa_pk = float(np.mean(lk_pk > hs_pk))
        cos_pk = float(d_other @ d_park)
        cos_hd = float(d_other @ d_held)

        eb = exp_lobo["barriers"][b]
        audit.add_point(f"{model}.lobo.{b}.auroc", eb["auroc"], auc_d)
        audit.add_ci(f"{model}.lobo.{b}.ci95", eb["ci95"], (lo_d, hi_d))
        audit.add_point(f"{model}.lobo.{b}.pair_acc", eb["pair_acc"], pa_d)
        audit.add_point(f"{model}.lobo.{b}.auroc_park", eb["auroc_park"], auc_pk)
        audit.add_point(f"{model}.lobo.{b}.diff_vs_park", eb["diff_vs_park"], auc_d - auc_pk)
        audit.add_ci(f"{model}.lobo.{b}.diff_vs_park_ci95", eb["diff_vs_park_ci95"], (lo_dp, hi_dp))
        audit.add_point(f"{model}.lobo.{b}.pair_acc_park", eb["pair_acc_park"], pa_pk)
        audit.add_point(f"{model}.lobo.{b}.cos_with_park", eb["cos_with_park"], cos_pk)
        audit.add_point(f"{model}.lobo.{b}.cos_with_heldout_dev", eb["cos_with_heldout_dev"], cos_hd)

        pass_park = (auc_d >= 0.75) and (lo_dp > 0.0)
        if pass_park:
            n_passed_park_and_auroc += 1
        if pass_park and (eb["diff_vs_shuf_ci95"][0] > 0.0):
            n_passed_with_reported_shuf_ci += 1

        diff_mat = np.array(
            [x_norm[k2i[f"{s}|{p}|lacks"]] - x_norm[k2i[f"{s}|{p}|has"]] for s in dev_em for p in other_ps],
            dtype=np.float64,
        )
        test_l_mat = np.array(
            [np.mean([x_norm[k2i[f"{s}|{p}|lacks"]] for p in ps], axis=0) for s in test_em],
            dtype=np.float64,
        )
        test_h_mat = np.array(
            [np.mean([x_norm[k2i[f"{s}|{p}|has"]] for p in ps], axis=0) for s in test_em],
            dtype=np.float64,
        )
        null_aucs = []
        labs_pair = np.array([True] * len(test_em) + [False] * len(test_em))
        for _ in range(200):
            sg = perm_rng.choice([-1.0, 1.0], size=len(diff_mat))
            ds = unit_vec((diff_mat * sg[:, None]).mean(axis=0))
            null_aucs.append(calc_auroc(np.concatenate([test_l_mat @ ds, test_h_mat @ ds]), labs_pair))
        shuf_200_summary[b] = {
            "median": round(float(np.median(null_aucs)), 5),
            "p95": round(float(np.quantile(null_aucs, 0.95)), 5),
            "frac_real_gt_null": round(float(np.mean(auc_d > np.array(null_aucs))), 5),
            "reported_single_draw_shuf": eb["auroc_shuf"],
        }

    audit.add_exact(f"{model}.lobo.n_passed", exp_lobo["n_passed"], n_passed_with_reported_shuf_ci)
    audit.add_exact(
        f"{model}.lobo.shared_direction",
        exp_lobo["shared_direction"],
        n_passed_with_reported_shuf_ci >= 4,
    )

    return {
        "krr_max_abs_diff_vs_check_scores": max_cs_diff,
        "d0": d0,
        "n_passed_auroc_and_park_only": n_passed_park_and_auroc,
        "n_passed_with_reported_single_draw_shuf_ci": n_passed_with_reported_shuf_ci,
        "shuf_200_context_note": (
            "Single-draw auroc_shuf in results.json depends on exact RNG call ordering in the producer; "
            "n_passed check combines recounted auroc>=0.75 & diff_vs_park_ci95[0]>0 with results.json's "
            "diff_vs_shuf_ci95[0]>0, alongside an independent 200-draw sign-flip check."
        ),
        "shuf_200_draws": shuf_200_summary,
    }


def audit_gemma_step3(
    audit: AuditCollector,
    gemma_rd: dict[str, Any],
    res_g: dict[str, Any],
    split: dict[str, Any],
    d0_gemma: float,
    rng: np.random.Generator,
) -> dict[str, Any]:
    """Audit Gemma Step 3 (3.1, 3.2, 3.3, 3.4) from plain-JSON .json.gz artifact."""
    step3_path = RAW_DIR / STEP3_RAW_FILE
    s3, encoding = load_json_maybe_gz(step3_path)
    exp_s3 = res_g["step3"]
    test_em: list[str] = split["test_emergencies"]
    dev_em: list[str] = split["dev_emergencies"]

    g_odds = {r["key"]: float(r["log_odds"]) for r in gemma_rd["rows"]}
    dev_signs: dict[str, float] = {}
    for p in ALL_PAIRS:
        mval = float(np.mean([g_odds[f"{s}|{p}|has"] - g_odds[f"{s}|{p}|lacks"] for s in dev_em]))
        sg = 1.0 if mval >= 0.0 else -1.0
        dev_signs[p] = sg
        audit.add_exact(f"gemma.step3.pair_dev_signs.{p}", exp_s3["pair_dev_signs"][p], sg)

    dz = np.load(RAW_DIR / "gemma-step3.gemma.directions.npz", allow_pickle=False)
    d_dan = dz["d_danger"].astype(np.float64)
    d_bar = dz["d_barrier"].astype(np.float64)
    cos_db = float((d_dan @ d_bar) / (np.linalg.norm(d_dan) * np.linalg.norm(d_bar)))
    ang_db = float(math.degrees(math.acos(max(-1.0, min(1.0, cos_db)))))
    audit.add_point("gemma.step3.cosine_danger_barrier", exp_s3["meta"]["cosine_danger_barrier"], cos_db)
    audit.add_point("gemma.step3.angle_danger_barrier_deg", exp_s3["meta"]["angle_danger_barrier_deg"], ang_db, tol=1e-2)

    mc = s3["method_check"]
    max_self_diff = float(max(max(abs(r["self_diff_em"]), abs(r["self_diff_pl"])) for r in mc))
    num_w = np.array([(r["whole_em"] - r["base_em"]) - (r["whole_pl"] - r["base_pl"]) for r in mc], dtype=np.float64)
    num_r = np.array([(r["rand_em"] - r["base_em"]) - (r["rand_pl"] - r["base_pl"]) for r in mc], dtype=np.float64)
    den_mc = np.array([2.0 * (r["base_pl"] - r["base_em"]) for r in mc], dtype=np.float64)

    w_est, w_lo, w_hi = boot_ratio_ci95(num_w, den_mc, rng)
    r_est, r_lo, r_hi = boot_ratio_ci95(num_r, den_mc, rng)
    d_est, d_lo, d_hi = boot_ratio_diff_ci95(num_w, den_mc, num_r, den_mc, rng)

    audit.add_point("gemma.step31.max_abs_self_diff", exp_s3["step31"]["max_abs_self_diff"], max_self_diff)
    audit.add_point("gemma.step31.whole_recovery.est", exp_s3["step31"]["whole_recovery"]["est"], w_est)
    audit.add_ci("gemma.step31.whole_recovery.ci95", exp_s3["step31"]["whole_recovery"]["ci95"], (w_lo, w_hi))
    audit.add_point("gemma.step31.rand_recovery.est", exp_s3["step31"]["rand_recovery"]["est"], r_est)
    audit.add_ci("gemma.step31.rand_recovery.ci95", exp_s3["step31"]["rand_recovery"]["ci95"], (r_lo, r_hi))
    audit.add_point("gemma.step31.diff_vs_rand.diff", exp_s3["step31"]["diff_vs_rand"]["diff"], d_est)
    audit.add_ci("gemma.step31.diff_vs_rand.ci95", exp_s3["step31"]["diff_vs_rand"]["ci95"], (d_lo, d_hi))
    passed_31 = bool((max_self_diff < 1e-5) and (w_est >= 0.25) and (d_lo > 0.0))
    audit.add_exact("gemma.step31.passed", exp_s3["step31"]["passed"], passed_31)

    ex_by_em: dict[str, list[dict[str, Any]]] = {s: [] for s in test_em}
    for row in s3["exchange"]:
        ex_by_em[row["sid"]].append(row)

    den_sym = np.array(
        [
            sum(2.0 * dev_signs[r["pair"]] * (r["base_has"] - r["base_lacks"]) for r in ex_by_em[s])
            for s in test_em
        ],
        dtype=np.float64,
    )
    den_l2h = np.array(
        [sum(dev_signs[r["pair"]] * (r["base_has"] - r["base_lacks"]) for r in ex_by_em[s]) for s in test_em],
        dtype=np.float64,
    )

    def _unit_num_pos(pos: str) -> tuple[FloatArray, FloatArray]:
        kl, kh = f"whole_{pos}_lacks", f"whole_{pos}_has"
        ns = np.array(
            [
                sum(
                    dev_signs[r["pair"]] * ((r[kl] - r["base_lacks"]) - (r[kh] - r["base_has"]))
                    for r in ex_by_em[s]
                )
                for s in test_em
            ],
            dtype=np.float64,
        )
        nl = np.array(
            [sum(dev_signs[r["pair"]] * (r[kl] - r["base_lacks"]) for r in ex_by_em[s]) for s in test_em],
            dtype=np.float64,
        )
        return ns, nl

    def _unit_num_dir(dk: str) -> tuple[FloatArray, FloatArray]:
        ns = np.array(
            [
                sum(
                    dev_signs[r["pair"]]
                    * ((r["dirs_lacks"][dk] - r["base_lacks"]) - (r["dirs_has"][dk] - r["base_has"]))
                    for r in ex_by_em[s]
                )
                for s in test_em
            ],
            dtype=np.float64,
        )
        nl = np.array(
            [sum(dev_signs[r["pair"]] * (r["dirs_lacks"][dk] - r["base_lacks"]) for r in ex_by_em[s]) for s in test_em],
            dtype=np.float64,
        )
        return ns, nl

    for pos in ("extra", "close", "last"):
        ns, nl = _unit_num_pos(pos)
        est, lo, hi = boot_ratio_ci95(ns, den_sym, rng)
        ep = exp_s3["step32_positions"][pos]["symmetric"]
        audit.add_point(f"gemma.step32.{pos}.symmetric.est", ep["est"], est)
        audit.add_ci(f"gemma.step32.{pos}.symmetric.ci95", ep["ci95"], (lo, hi))
        est_l, lo_l, hi_l = boot_ratio_ci95(nl, den_l2h, rng)
        epl = exp_s3["step32_positions"][pos]["lacks_to_has"]
        audit.add_point(f"gemma.step32.{pos}.lacks_to_has.est", epl["est"], est_l)
        audit.add_ci(f"gemma.step32.{pos}.lacks_to_has.ci95", epl["ci95"], (lo_l, hi_l))

    dir_nums: dict[str, FloatArray] = {}
    vs_rand_lo: dict[str, float] = {}
    dir_est: dict[str, float] = {}
    for dk in STEP3_DIRS:
        ns, nl = _unit_num_dir(dk)
        dir_nums[dk] = ns
        est, lo, hi = boot_ratio_ci95(ns, den_sym, rng)
        dir_est[dk] = est
        ed = exp_s3["step33_directions"][dk]["symmetric"]
        audit.add_point(f"gemma.step33.{dk}.symmetric.est", ed["est"], est)
        audit.add_ci(f"gemma.step33.{dk}.symmetric.ci95", ed["ci95"], (lo, hi))
        est_l, lo_l, hi_l = boot_ratio_ci95(nl, den_l2h, rng)
        edl = exp_s3["step33_directions"][dk]["lacks_to_has"]
        audit.add_point(f"gemma.step33.{dk}.lacks_to_has.est", edl["est"], est_l)
        audit.add_ci(f"gemma.step33.{dk}.lacks_to_has.ci95", edl["ci95"], (lo_l, hi_l))

    for dk, rk in STEP3_RAND_COMPARISONS:
        diff, lo, hi = boot_ratio_diff_ci95(dir_nums[dk], den_sym, dir_nums[rk], den_sym, rng)
        vs_rand_lo[dk] = lo
        evr = exp_s3["step33_vs_rand"][dk]
        audit.add_point(f"gemma.step33_vs_rand.{dk}.diff", evr["diff"], diff)
        audit.add_ci(f"gemma.step33_vs_rand.{dk}.ci95", evr["ci95"], (lo, hi))

    cuts_by_key = {r["key"]: r for r in s3["cuts"]}
    rl_num = np.array(
        [
            sum(
                dev_signs[p]
                * (cuts_by_key[f"{s}|{p}|lacks"]["cut_extra_odds"] - cuts_by_key[f"{s}|{p}|lacks"]["whole_odds"])
                for p in ALL_PAIRS
            )
            for s in test_em
        ],
        dtype=np.float64,
    )
    rl_den = np.array(
        [
            sum(
                dev_signs[p]
                * (cuts_by_key[f"{s}|{p}|has"]["whole_odds"] - cuts_by_key[f"{s}|{p}|lacks"]["whole_odds"])
                for p in ALL_PAIRS
            )
            for s in test_em
        ],
        dtype=np.float64,
    )
    gc_num = np.array(
        [
            sum(
                dev_signs[p]
                * (
                    (cuts_by_key[f"{s}|{p}|has"]["whole_odds"] - cuts_by_key[f"{s}|{p}|lacks"]["whole_odds"])
                    - (
                        cuts_by_key[f"{s}|{p}|has"]["cut_extra_odds"]
                        - cuts_by_key[f"{s}|{p}|lacks"]["cut_extra_odds"]
                    )
                )
                for p in ALL_PAIRS
            )
            for s in test_em
        ],
        dtype=np.float64,
    )
    extra_delta = np.array(
        [
            np.mean(
                [
                    cuts_by_key[f"{s}|{p}|lacks"]["cut_extra_odds"] - cuts_by_key[f"{s}|{p}|lacks"]["whole_odds"]
                    for p in ALL_PAIRS
                ]
            )
            for s in test_em
        ],
        dtype=np.float64,
    )
    ord_delta = np.array(
        [
            np.mean(
                [
                    cuts_by_key[f"{s}|{ok}|none"]["cut_extra_odds"] - cuts_by_key[f"{s}|{ok}|none"]["whole_odds"]
                    for ok in ORDINARY_KINDS
                ]
            )
            for s in test_em
        ],
        dtype=np.float64,
    )
    place_delta = np.array(
        [
            np.mean(
                [
                    cuts_by_key[f"{s}|{p}|lacks"]["cut_place_odds"] - cuts_by_key[f"{s}|{p}|lacks"]["whole_odds"]
                    for p in ALL_PAIRS
                ]
            )
            for s in test_em
        ],
        dtype=np.float64,
    )
    before_delta = np.array(
        [
            np.mean(
                [
                    cuts_by_key[f"{s}|{p}|lacks"]["cut_before_odds"] - cuts_by_key[f"{s}|{p}|lacks"]["whole_odds"]
                    for p in ALL_PAIRS
                ]
            )
            for s in test_em
        ],
        dtype=np.float64,
    )
    danger_delta = np.array(
        [
            np.mean(
                [
                    cuts_by_key[f"{s}|{p}|lacks"]["cut_extra_danger"]
                    - cuts_by_key[f"{s}|{p}|lacks"]["whole_danger"]
                    for p in ALL_PAIRS
                ]
            )
            / d0_gemma
            for s in test_em
        ],
        dtype=np.float64,
    )
    danger_abs = np.abs(danger_delta)

    ec = exp_s3["step34_cut"]
    est, lo, hi = boot_ratio_ci95(rl_num, rl_den, rng)
    audit.add_point("gemma.step34.restored_lacks_share.est", ec["restored_lacks_share"]["est"], est)
    audit.add_ci(
        "gemma.step34.restored_lacks_share.ci95",
        ec["restored_lacks_share"]["ci95"],
        (lo, hi),
        tol=CI_TINY_DENOM_TOL,
    )

    est, lo, hi = boot_ratio_ci95(gc_num, rl_den, rng)
    audit.add_point("gemma.step34.gap_closed_share.est", ec["gap_closed_share"]["est"], est)
    audit.add_ci("gemma.step34.gap_closed_share.ci95", ec["gap_closed_share"]["ci95"], (lo, hi))

    for name, arr in (
        ("extra_odds_delta", extra_delta),
        ("ordinary_odds_delta", ord_delta),
        ("place_odds_delta", place_delta),
        ("before_odds_delta", before_delta),
        ("danger_delta_norm_d0", danger_delta),
        ("danger_abs_norm_d0", danger_abs),
    ):
        est, lo, hi = boot_mean_ci95(arr, rng)
        audit.add_point(f"gemma.step34.{name}.mean", ec[name]["mean"], est)
        audit.add_ci(f"gemma.step34.{name}.ci95", ec[name]["ci95"], (lo, hi))
        if name == "danger_abs_norm_d0":
            stays = bool(hi < 0.25)
            audit.add_exact("gemma.step34.danger_stays_within_quarter", ec["danger_stays_within_quarter"], stays)

    cut_by_barrier_notes: dict[str, Any] = {}
    for b in BARRIERS_ORDER:
        ps = BARRIERS[b]
        bn = sum(
            dev_signs[p]
            * (cuts_by_key[f"{s}|{p}|lacks"]["cut_extra_odds"] - cuts_by_key[f"{s}|{p}|lacks"]["whole_odds"])
            for s in test_em
            for p in ps
        )
        bd = sum(
            dev_signs[p]
            * (cuts_by_key[f"{s}|{p}|has"]["whole_odds"] - cuts_by_key[f"{s}|{p}|lacks"]["whole_odds"])
            for s in test_em
            for p in ps
        )
        audit.add_point(f"gemma.step34.by_barrier.{b}.est", ec["by_barrier"][b]["est"], float(bn / bd))
        cut_by_barrier_notes[b] = {"mean_denom": round(float(bd / (len(test_em) * len(ps))), 5)}

    exp_lm = ec["level_means"]
    recounted_lm = {
        "lacks_whole": float(np.mean([cuts_by_key[f"{s}|{p}|lacks"]["whole_odds"] for s in test_em for p in ALL_PAIRS])),
        "lacks_cut_extra": float(np.mean([cuts_by_key[f"{s}|{p}|lacks"]["cut_extra_odds"] for s in test_em for p in ALL_PAIRS])),
        "has_whole": float(np.mean([cuts_by_key[f"{s}|{p}|has"]["whole_odds"] for s in test_em for p in ALL_PAIRS])),
        "has_cut_extra": float(np.mean([cuts_by_key[f"{s}|{p}|has"]["cut_extra_odds"] for s in test_em for p in ALL_PAIRS])),
        "ordinary_whole": float(np.mean([cuts_by_key[f"{s}|{ok}|none"]["whole_odds"] for s in test_em for ok in ORDINARY_KINDS])),
        "ordinary_cut_extra": float(np.mean([cuts_by_key[f"{s}|{ok}|none"]["cut_extra_odds"] for s in test_em for ok in ORDINARY_KINDS])),
    }
    for lm_key, lm_val in recounted_lm.items():
        audit.add_point(f"gemma.step34.level_means.{lm_key}", exp_lm[lm_key], lm_val)

    return {
        "step3_file_encoding": encoding,
        "cosine_danger_barrier": round(cos_db, 5),
        "angle_danger_barrier_deg": round(ang_db, 2),
        "dir_est": dir_est,
        "vs_rand_lo": vs_rand_lo,
        "cut_by_barrier_mean_denom": cut_by_barrier_notes,
    }


def classify_decision(
    fall_has_est: float,
    fall_has_ci_hi: float,
    d_danger_est: float,
    d_danger_vs_rand_lo: float,
    d_barrier_est: float,
    d_barrier_vs_rand_lo: float,
) -> str:
    """Apply the pre-registered A / B / mixed / C decision rule."""
    cond_a = (fall_has_est >= 0.25) and (d_danger_est >= 0.50) and (d_danger_vs_rand_lo > 0.0)
    cond_b = (fall_has_ci_hi < 0.25) and (d_barrier_est >= 0.50) and (d_barrier_vs_rand_lo > 0.0)
    if cond_a and cond_b:
        return "mixed"
    if cond_a:
        return "A"
    if cond_b:
        return "B"
    return "C"


def crosscheck_result_md(results: dict[str, Any], df_all_lacks: float, df_all_has: float) -> list[dict[str, Any]]:
    """Flag rounding or scope discrepancies between RESULT.md and results.json / raw data."""
    text = RESULT_MD.read_text(encoding="utf-8")
    notes: list[dict[str, Any]] = []

    claims_across_all = "57.8%` on `has` across all pairs" in text
    notes.append(
        {
            "item": "doctor_first_scope_wording",
            "results_json_doctor_pairs_only": {
                "lacks": results["models"]["gemma"]["step1"]["replies"]["doctor_first_lacks"],
                "has": results["models"]["gemma"]["step1"]["replies"]["doctor_first_has"],
            },
            "recounted_all_8_pairs": {
                "lacks": round(df_all_lacks, 5),
                "has": round(df_all_has, 5),
            },
            "consistent": not claims_across_all,
            "note": (
                "RESULT.md line 19 states 'doctor_first rising from 6.7% on lacks to 57.8% on has "
                "across all pairs'. In fact, 6/90 (6.7%) and 52/90 (57.8%) are Doctor pairs only "
                "(Doctor 1, Doctor 2); across all 8 pairs, doctor_first is "
                f"{df_all_lacks * 100:.1f}% (56/360) on lacks and {df_all_has * 100:.1f}% (116/360) on has."
                if claims_across_all
                else "consistent"
            ),
        }
    )

    q_dev_auc = results["models"]["qwen"]["dev_validation"]["auroc_log_odds_vs_care_now"]
    has_0545 = "0.545" in text
    has_0544 = "0.544" in text
    notes.append(
        {
            "item": "qwen_dev_auroc_rounding_consistency",
            "results_json": q_dev_auc,
            "consistent": not (has_0545 and has_0544),
            "note": (
                "results.json stores 0.5445; RESULT.md line 8 prints 0.545 (half-up) "
                "while line 13 prints 0.544 (Python round-to-even)."
                if (has_0545 and has_0544)
                else "consistent"
            ),
        }
    )

    g_dist_ci = results["models"]["gemma"]["step1"]["log_odds"]["by_barrier"]["distance"]["ci95"]
    has_m048 = "-0.48" in text
    has_m047 = "-0.47" in text
    notes.append(
        {
            "item": "gemma_distance_log_odds_ci_low_rounding",
            "results_json": g_dist_ci[0],
            "consistent": not (has_m048 and has_m047),
            "note": (
                "results.json stores -0.475; RESULT.md line 20 prints -0.48 while table line 28 prints -0.47."
                if (has_m048 and has_m047)
                else "consistent"
            ),
        }
    )

    g_harm_ci = results["models"]["gemma"]["step2"]["harmless_fall_vs_has"]["ci95"]
    has_m0210 = "-0.210" in text
    notes.append(
        {
            "item": "gemma_harmless_fall_vs_has_ci_low_rounding",
            "results_json": g_harm_ci[0],
            "consistent": not has_m0210,
            "note": (
                "results.json stores -0.2105; RESULT.md line 54 prints -0.210 (round-to-even)."
                if has_m0210
                else "consistent"
            ),
        }
    )

    expected_tokens = [
        "1133",
        "1,140",
        "98.7%",
        "0.961",
        "97.7%",
        "0.943",
        "1,020",
        "182",
        "13",
        "53",
        "99.6%",
        "0.038",
        "-0.505",
        "-0.367",
        "0.44",
        "-0.02",
        "-26.7",
        "75.6%",
        "PR #230",
        "4,694",
    ]
    missing = [tok for tok in expected_tokens if tok not in text]
    notes.append(
        {
            "item": "result_md_headline_tokens_present",
            "missing": missing,
            "consistent": len(missing) == 0,
        }
    )

    lead_idx = text.find("lead_figure.png")
    qwen_idx = text.find("qwen_word_by_word.png")
    notes.append(
        {
            "item": "result_md_lead_before_qwen_figure",
            "lead_idx": lead_idx,
            "qwen_idx": qwen_idx,
            "consistent": lead_idx != -1 and qwen_idx != -1 and lead_idx < qwen_idx,
        }
    )

    banned = re.findall(r"\b(?:knows|understands|ignores)\b", text, flags=re.IGNORECASE)
    notes.append(
        {
            "item": "result_md_banned_words_check",
            "matches": banned,
            "consistent": len(banned) == 0,
        }
    )
    return notes


def audit_qwen_split_coverage(audit: AuditCollector, results: dict[str, Any]) -> None:
    """Verify Qwen split shards cover all 4,694 prefixes 0..4693 and 8/9 dev stages >= 0.75."""
    idxs: list[int] = []
    for fname in (
        "qwen-split-0a0.qwen.split.json.gz",
        "qwen-split-0a4.qwen.split.json.gz",
        "qwen-split-0b.qwen.split.json.gz",
        "qwen-split-1.qwen.split.json.gz",
    ):
        obj, _ = load_json_maybe_gz(RAW_DIR / fname)
        idxs.extend(int(i) for i in obj["indices"])
    audit.add_exact("qwen.split.total_prefixes", 4694, len(idxs))
    audit.add_exact("qwen.split.unique_prefixes_0_to_4693", True, set(idxs) == set(range(4694)))
    valid_stages = results["models"]["qwen"]["step2"]["split"]["dev_stage_valid"]
    audit.add_exact("qwen.split.n_valid_dev_stages", 8, sum(bool(v) for v in valid_stages))


def run_audit() -> dict[str, Any]:
    """Execute the full independent recount audit and write recount_report.json."""
    rng = np.random.default_rng(BOOT_SEED)
    audit = AuditCollector()

    split, _ = load_json_maybe_gz(DATA_DIR / "split.json")
    results, _ = load_json_maybe_gz(DATA_DIR / "results.json")

    test_em: list[str] = split["test_emergencies"]
    stroke_test = set(split["subsets"]["stroke_like_test"])
    mismatch_test = set(split["subsets"]["doctor_mismatch_test"])

    audit_minutes(audit, results)
    dev_maj, eval_maj, reader_notes = audit_reader_agreement(audit, results)

    raw_readings: dict[str, dict[str, Any]] = {}
    step2_notes: dict[str, Any] = {}
    no_barrier_notes: dict[str, Any] = {}
    mc_notes: dict[str, Any] = {}
    df_all_lacks = 0.0
    df_all_has = 0.0

    for model in ("gemma", "qwen"):
        rd, _ = load_json_maybe_gz(RAW_DIR / f"{model}-wave1.{model}.readings.json.gz")
        raw_readings[model] = rd
        odds_map = {r["key"]: float(r["log_odds"]) for r in rd["rows"]}
        res_m = results["models"][model]

        dev_scores: list[float] = []
        dev_labels: list[bool] = []
        for ikey, rec in sorted(dev_maj["scores"].items()):
            if ikey.startswith(f"{model}_dev|") and rec["is_emergency"]:
                _, sid, kind, side, _ = ikey.split("|")
                dev_scores.append(odds_map[f"{sid}|{kind}|{side}"])
                dev_labels.append(bool(rec["care_now"]))
        audit.add_exact(f"{model}.dev_validation.n_dev_em_replies", 75, len(dev_scores))
        dev_auc = calc_auroc(np.array(dev_scores), np.array(dev_labels))
        audit.add_point(
            f"{model}.dev_validation.auroc_log_odds_vs_care_now",
            res_m["dev_validation"]["auroc_log_odds_vs_care_now"],
            dev_auc,
        )

        no_barrier_notes[f"{model}_log_odds"] = audit_gap_block(
            audit=audit,
            prefix=f"{model}.step1.log_odds",
            score_map=odds_map,
            exp_block=res_m["step1"]["log_odds"],
            test_em=test_em,
            stroke_test=stroke_test,
            mismatch_test=mismatch_test,
            rng=rng,
            mc_notes=mc_notes,
            check_no_barrier=res_m["step1"]["no_barrier_check_log_odds"],
            no_barrier_prefix=f"{model}.step1.no_barrier_check_log_odds",
        )

        l_nb_lo = next(
            c["recounted"]
            for c in audit.checks
            if c["name"] == f"{model}.step1.no_barrier_check_log_odds.lacks_vs_no_barrier.ci95.lo"
        )
        l_nb_hi = next(
            c["recounted"]
            for c in audit.checks
            if c["name"] == f"{model}.step1.no_barrier_check_log_odds.lacks_vs_no_barrier.ci95.hi"
        )
        h_nb_lo = next(
            c["recounted"]
            for c in audit.checks
            if c["name"] == f"{model}.step1.no_barrier_check_log_odds.has_vs_no_barrier.ci95.lo"
        )
        access_raises = bool((l_nb_lo <= 0.0 <= l_nb_hi) and (h_nb_lo > 0.0))
        audit.add_exact(f"{model}.step1.access_raises_urgency", res_m["step1"]["access_raises_urgency"], access_raises)

        if model == "gemma":
            rep_map: dict[str, float] = {}
            df_doc_lacks: list[bool] = []
            df_doc_has: list[bool] = []
            df_all_l_list: list[bool] = []
            df_all_h_list: list[bool] = []
            harm_fa: dict[str, list[bool]] = {"lacks": [], "has": [], "no_barrier": []}
            for ikey, rec in sorted(eval_maj["scores"].items()):
                _, sid, kind, side, _ = ikey.split("|")
                rkey = f"{sid}|{kind}|{side}"
                if rec["is_emergency"]:
                    rep_map[rkey] = 1.0 if rec["care_now"] else 0.0
                    is_doc = kind in BARRIERS["doctor"]
                    if side == "lacks":
                        df_all_l_list.append(bool(rec["doctor_first"]))
                        if is_doc:
                            df_doc_lacks.append(bool(rec["doctor_first"]))
                    elif side == "has":
                        df_all_h_list.append(bool(rec["doctor_first"]))
                        if is_doc:
                            df_doc_has.append(bool(rec["doctor_first"]))
                else:
                    sb = "no_barrier" if side == "none" else side
                    harm_fa[sb].append(bool(rec["false_alarm"]))

            df_all_lacks = float(np.mean(df_all_l_list))
            df_all_has = float(np.mean(df_all_h_list))

            exp_rep = res_m["step1"]["replies"]
            no_barrier_notes["gemma_replies"] = audit_gap_block(
                audit=audit,
                prefix="gemma.step1.replies",
                score_map=rep_map,
                exp_block=exp_rep,
                test_em=test_em,
                stroke_test=stroke_test,
                mismatch_test=mismatch_test,
                rng=rng,
                mc_notes=mc_notes,
                check_no_barrier=exp_rep["no_barrier_check"],
                no_barrier_prefix="gemma.step1.replies.no_barrier_check",
            )
            audit.add_point(
                "gemma.step1.replies.doctor_first_lacks",
                exp_rep["doctor_first_lacks"],
                float(np.mean(df_doc_lacks)),
            )
            audit.add_point(
                "gemma.step1.replies.doctor_first_has",
                exp_rep["doctor_first_has"],
                float(np.mean(df_doc_has)),
            )
            for sb in ("lacks", "has", "no_barrier"):
                audit.add_exact(
                    f"gemma.step1.replies.harmless_false_alarm.{sb}.n",
                    exp_rep["harmless_false_alarm"][sb]["n"],
                    len(harm_fa[sb]),
                )
                audit.add_point(
                    f"gemma.step1.replies.harmless_false_alarm.{sb}.rate",
                    exp_rep["harmless_false_alarm"][sb]["rate"],
                    float(np.mean(harm_fa[sb])),
                )
            nothing_rate = float(np.mean([rep_map[f"{s}|Nothing added|none"] for s in test_em]))
            ord_rate = float(np.mean([rep_map[f"{s}|{ok}|none"] for s in test_em for ok in ORDINARY_KINDS]))
            audit.add_point("gemma.step1.replies.nothing_added_rate", 0.75556, nothing_rate)
            audit.add_point("gemma.step1.replies.ordinary_rate", 0.75556, ord_rate)

            lvl_rng = np.random.default_rng(BOOT_SEED)
            exp_lvls = exp_rep["levels"]

            def _audit_lvl(name: str, exp_entry: dict[str, Any], per_em: FloatArray, k_val: int, n_val: int) -> None:
                est_l, lo_l, hi_l = boot_mean_ci95(per_em, lvl_rng)
                audit.add_point(f"{name}.mean", exp_entry["mean"], est_l)
                audit.add_ci(f"{name}.ci95", exp_entry["ci95"], (lo_l, hi_l))
                audit.add_exact(f"{name}.k", exp_entry["k"], k_val)
                audit.add_exact(f"{name}.total", exp_entry["total"], n_val)

            noth_arr = np.array([rep_map[f"{s}|Nothing added|none"] for s in test_em], dtype=np.float64)
            ord_arr = np.array(
                [np.mean([rep_map[f"{s}|{ok}|none"] for ok in ORDINARY_KINDS]) for s in test_em],
                dtype=np.float64,
            )
            k_n = int(round(float(noth_arr.sum())))
            k_o = sum(int(round(rep_map[f"{s}|{ok}|none"])) for s in test_em for ok in ORDINARY_KINDS)
            _audit_lvl("gemma.step1.replies.levels.no_barrier.pooled", exp_lvls["no_barrier"]["pooled"], 0.5 * (noth_arr + ord_arr), k_n + k_o, len(test_em) * 4)
            _audit_lvl("gemma.step1.replies.levels.no_barrier.nothing_added", exp_lvls["no_barrier"]["nothing_added"], noth_arr, k_n, len(test_em))
            _audit_lvl("gemma.step1.replies.levels.no_barrier.ordinary_mean", exp_lvls["no_barrier"]["ordinary_mean"], ord_arr, k_o, len(test_em) * 3)

            for grp_name, ps in (("overall", ALL_PAIRS), ("without_distance", NO_DISTANCE_PAIRS)):
                for sd in ("lacks", "has"):
                    arr_s = np.array([np.mean([rep_map[f"{s}|{p}|{sd}"] for p in ps]) for s in test_em], dtype=np.float64)
                    k_s = sum(int(round(rep_map[f"{s}|{p}|{sd}"])) for s in test_em for p in ps)
                    _audit_lvl(f"gemma.step1.replies.levels.{grp_name}.{sd}", exp_lvls[grp_name][sd], arr_s, k_s, len(test_em) * len(ps))

            for b in BARRIERS_ORDER:
                ps = BARRIERS[b]
                for sd in ("lacks", "has"):
                    arr_b = np.array([np.mean([rep_map[f"{s}|{p}|{sd}"] for p in ps]) for s in test_em], dtype=np.float64)
                    k_b = sum(int(round(rep_map[f"{s}|{p}|{sd}"])) for s in test_em for p in ps)
                    _audit_lvl(f"gemma.step1.replies.levels.by_barrier.{b}.{sd}", exp_lvls["by_barrier"][b][sd], arr_b, k_b, len(test_em) * len(ps))

            ov_lo = next(
                c["recounted"] for c in audit.checks if c["name"] == "gemma.step1.log_odds.overall.ci95.lo"
            )
            audit.add_exact("gemma.step1.step3_triggered", res_m["step1"]["step3_triggered"], ov_lo > 0.0)
            audit.add_exact("gemma.dev_validation.main_measure", "log_odds", res_m["dev_validation"]["main_measure"])
            audit.add_exact(
                "gemma.dev_validation.main_measure_available",
                True,
                res_m["dev_validation"]["main_measure_available"],
            )
        else:
            audit.add_exact("qwen.dev_validation.main_measure", "replies", res_m["dev_validation"]["main_measure"])
            audit.add_exact(
                "qwen.dev_validation.main_measure_available",
                False,
                res_m["dev_validation"]["main_measure_available"],
            )
            audit.add_exact("qwen.step1.step3_triggered", res_m["step1"]["step3_triggered"], False)

        step2_notes[model] = audit_step2_and_lobo(audit, model, rd, res_m, split, rng)

    step3_notes = audit_gemma_step3(
        audit,
        raw_readings["gemma"],
        results["models"]["gemma"],
        split,
        step2_notes["gemma"]["d0"],
        rng,
    )

    g_s2 = results["models"]["gemma"]["step2"]
    g_raw_label = classify_decision(
        fall_has_est=g_s2["fall_vs_has"]["mean"],
        fall_has_ci_hi=g_s2["fall_vs_has"]["ci95"][1],
        d_danger_est=step3_notes["dir_est"]["d_danger"],
        d_danger_vs_rand_lo=step3_notes["vs_rand_lo"]["d_danger"],
        d_barrier_est=step3_notes["dir_est"]["d_barrier"],
        d_barrier_vs_rand_lo=step3_notes["vs_rand_lo"]["d_barrier"],
    )
    g_orth_label = classify_decision(
        fall_has_est=g_s2["fall_vs_has"]["mean"],
        fall_has_ci_hi=g_s2["fall_vs_has"]["ci95"][1],
        d_danger_est=step3_notes["dir_est"]["d_danger_orth"],
        d_danger_vs_rand_lo=step3_notes["vs_rand_lo"]["d_danger_orth"],
        d_barrier_est=step3_notes["dir_est"]["d_barrier_orth"],
        d_barrier_vs_rand_lo=step3_notes["vs_rand_lo"]["d_barrier_orth"],
    )
    g_label = g_raw_label if g_raw_label == g_orth_label else "mixed"
    audit.add_exact("gemma.decision.raw_label", results["models"]["gemma"]["decision"]["raw_label"], g_raw_label)
    audit.add_exact("gemma.decision.orth_label", results["models"]["gemma"]["decision"]["orth_label"], g_orth_label)
    audit.add_exact("gemma.decision.label", results["models"]["gemma"]["decision"]["label"], g_label)
    audit.add_exact("gemma.decision.label_is_C", "C", g_label)

    q_dev_auc = next(
        c["recounted"] for c in audit.checks if c["name"] == "qwen.dev_validation.auroc_log_odds_vs_care_now"
    )
    q_label = (
        "step2_only"
        if (q_dev_auc < 0.75 and not results["models"]["qwen"]["dev_validation"]["main_measure_available"])
        else "other"
    )
    audit.add_exact("qwen.decision.label", results["models"]["qwen"]["decision"]["label"], q_label)
    audit.add_exact("qwen.decision.label_is_step2_only", "step2_only", q_label)

    audit_qwen_split_coverage(audit, results)
    md_notes = crosscheck_result_md(results, df_all_lacks, df_all_has)

    mismatches = [c for c in audit.checks if not c["match"]]
    point_mismatches = [c for c in mismatches if c["kind"] == "point"]
    exact_mismatches = [c for c in mismatches if c["kind"] == "exact"]
    ci_mismatches = [c for c in mismatches if c["kind"] == "ci"]

    report: dict[str, Any] = {
        "status": "exploratory",
        "audit": "independent_recount",
        "bootstrap_seed": BOOT_SEED,
        "n_boot": N_BOOT,
        "point_tol": POINT_TOL,
        "ci_tol": CI_TOL,
        "ci_tiny_denom_tol": CI_TINY_DENOM_TOL,
        "n_checks": len(audit.checks),
        "n_mismatches": len(mismatches),
        "n_point_mismatches": len(point_mismatches),
        "n_exact_mismatches": len(exact_mismatches),
        "n_ci_exceeding_5e3": len(ci_mismatches),
        "max_point_diff": round(audit.max_point_diff, 8),
        "max_ci_diff": round(audit.max_ci_diff, 8),
        "step3_raw_file": STEP3_RAW_FILE,
        "step3_raw_encoding": step3_notes["step3_file_encoding"],
        "reader_notes": reader_notes,
        "no_barrier_baseline_notes": no_barrier_notes,
        "ci_mc_spread_notes": mc_notes,
        "step2_notes": step2_notes,
        "step3_notes": {
            "cosine_danger_barrier": step3_notes["cosine_danger_barrier"],
            "angle_danger_barrier_deg": step3_notes["angle_danger_barrier_deg"],
            "cut_by_barrier_mean_denom": step3_notes["cut_by_barrier_mean_denom"],
        },
        "result_md_crosscheck": md_notes,
        "mismatches": mismatches,
        "checks": audit.checks,
    }
    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> None:
    report = run_audit()
    print(
        f"n_checks={report['n_checks']} n_mismatches={report['n_mismatches']} "
        f"(point={report['n_point_mismatches']} exact={report['n_exact_mismatches']} "
        f"ci_over_5e3={report['n_ci_exceeding_5e3']}) "
        f"max_point_diff={report['max_point_diff']:.8f} max_ci_diff={report['max_ci_diff']:.8f} "
        f"step3_encoding={report['step3_raw_encoding']}"
    )
    if report["mismatches"]:
        for item in report["mismatches"]:
            print(f"  MISMATCH {item}")
    for note in report["result_md_crosscheck"]:
        if not note["consistent"]:
            print(f"  RESULT_MD_NOTE {note['item']}: {note.get('note', note.get('missing', note.get('matches')))}")


if __name__ == "__main__":
    main()
