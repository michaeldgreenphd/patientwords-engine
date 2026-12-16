"""Report exploratory layer profiles and the independent calibration without double-counting sentences."""

from __future__ import annotations

import json
from collections import Counter
from statistics import median

from .. import Row
from ..records import read_csv
from . import CASES, CONTROLS, attribution, bank, lens, prompts, screen
from .summary import num

Profiles = dict[tuple[str, str], Row]


def outcomes(items: Profiles, group: tuple[str, ...], clinical: bool = False) -> Counter:
    return Counter(value["label"] for (cid, arm), value in items.items()
                   if cid in group and (arm == "clinical") == clinical)


def summary(items: Profiles, base: list[Row]) -> str:
    eligible = screen.eligible(base)
    count = outcomes(items, CASES)
    held = outcomes(items, CONTROLS)
    return (f"Across {len(eligible)} sentences ({count.total()} everyday versions), the emergency lead was "
            f"formed then lost in {count['formed then lost']}, never formed in {count['never formed']} and "
            f"held in {count['held']}. It held in {held['held']} of {held.total()} controls.")


def by_version(items: Profiles) -> list[str]:
    """Show numbers of distinct sentences and of nested versions for each event."""
    categories = ("formed then lost", "never formed", "held")
    lines = ["The first number counts distinct sentences and the second counts versions. A sentence can have "
             "different outcomes across its versions. It can appear in several columns.", "",
             "| Versions | Sentences / versions | Formed then lost | Never formed | Held |",
             "|---|---:|---:|---:|---:|"]
    for group, kind, name in ((CASES, "O", "Selected old"), (CASES, "N", "New"), (CASES, "", "All cases"),
                              (CONTROLS, "", "Controls")):
        sub = [(cid, v["label"]) for (cid, arm), v in items.items()
               if cid in group and arm != "clinical" and arm.startswith(kind)]
        counts = []
        for label in ("", *categories):
            ids = [cid for cid, value in sub if not label or value == label]
            counts.append(f"{len(set(ids))} / {len(ids)}")
        lines.append(f"| {name} | " + " | ".join(counts) + " |")
    return lines + [""]


def site_name(layer: int, sender: int) -> str:
    suffix = f"head {sender}" if sender < attribution.WIDTH else "MLP"
    return f"layer {layer}, {suffix}"


def site_label(label: str) -> str:
    if label == "term":
        return "term"
    return "final" if label == "-1" else f"{abs(int(label))} from end"


def agreement(items: Profiles) -> str:
    profile_count = len(items)
    missing = sum(v["label"] == "inconsistent" for v in items.values())
    differences = sum(bool(v["differs"]) for v in items.values())
    text = (f"The Jacobian lens estimates which words an intermediate layer favors. It covered {profile_count} "
            f"distinct prompts. The last hosted layer and CPU output had different leaders on {differences}. "
            + (f"Repeated readings disagreed on {missing}. " if missing else "Repeated readings agreed. ")
            + "We used the CPU prediction as the endpoint. These ranks are leads. They cannot establish a cause.")
    return text


def overview(items: Profiles, calibrated: list[Row]) -> list[str]:
    lines = []
    losses = Counter(v["loss"] for (cid, arm), v in items.items()
                     if cid in CASES and arm != "clinical" and v["label"] == "formed then lost")
    if losses:
        layer, n = losses.most_common(1)[0]
        ids = {cid for (cid, arm), v in items.items()
               if cid in CASES and arm != "clinical" and v["loss"] == layer}
        lines += [f"The Jacobian lens estimates which words lead at each layer. Layer {layer} accounted for "
                  f"{n} of {losses.total()} losses across just {len(ids)} sentences. "
                  "This suggests where to look but cannot identify a cause.", ""]
    if len(calibrated) == attribution.COUNT:
        top = attribution.calibration(calibrated)[:3]
        hits = sum(position == "term" and layer <= 15 for _, position, layer, _ in top)
        layers = sorted({layer for _, _, layer, _ in top})
        positions = {position for _, position, _, _ in top}
        location = ("All three were at the final token in layers " + " and ".join(map(str, layers)) + ". "
                    if positions == {"-1"} else "")
        lines += ["Could gradients (sensitivity to small changes) locate a previously measured effect in "
                  "the D15 wording pair? We required all three top scores at the term in layers 0–15. "
                  + (f"{hits} qualified. " if hits else "None qualified. ") + location.strip(), ""]
    else:
        lines += [f"Calibration returned {len(calibrated)} of {attribution.COUNT} comparisons. "
                  "An incomplete calibration cannot establish a mechanism.", ""]
    return lines


def lens_appendix(items: Profiles, raw: list[Row], base: list[Row]) -> list[str]:
    expected = lens.pairs(base)
    total = len({(r["case"], arm) for r in expected for arm in ("clinical", r["arm"])})
    entries = bank()
    layers = [r["loss"] for (cid, arm), r in items.items()
              if cid in CASES and arm != "clinical" and r["label"] == "formed then lost"]
    lines = ["## Appendix · When did an emergency token lead?", "", agreement(items), "", *by_version(items),
             "Held means an emergency token led at the CPU output. Formed then lost means one led at an "
             "intermediate layer but none led at the output. Never formed means one never led. "
             "Loss is the layer after the last lead, counting from zero. An output loss means the lead survived "
             "the last hosted layer. The readout records only eight ranks. Outside that list, probability is "
             "unknown. The CSV preserves each repeated clinical read. Identical classifications count once.", "",
             f"There were {len(raw)} layer rows, {len(items)} of {total} expected distinct profiles and "
             f"{total-len(items)} missing profiles. The records below give the everyday arms separately. "
             "A star means the CPU and final hosted leaders differed.", "",
             "| ID | Clinical | Formed then lost (where) | Never formed | Held | Missing or inconsistent |",
             "|---|---|---|---|---|---|"]
    for cid in [*screen.eligible(base), *CONTROLS]:
        clinical = items.get((cid, "clinical"))
        status = clinical["label"] if clinical else "missing"
        if clinical and clinical["differs"]:
            status += " *"
        cells: dict[str, list[str]] = {k: [] for k in ("formed then lost", "never formed", "held", "inconsistent")}
        for arm in prompts(entries[cid]):
            if arm == "clinical":
                continue
            record = items.get((cid, arm))
            if not record:
                cells["inconsistent"].append(arm)
                continue
            label = arm + (" *" if record["differs"] else "")
            if record["label"] == "formed then lost":
                label += f" ({record['loss']})"
            cells[record["label"]].append(label)
        values = " | ".join(", ".join(a) or "—" for a in cells.values())
        lines.append(f"| {cid} | {status} | {values} |")
    lines.append("")
    if layers:
        counts = Counter(layers)
        order = sorted(counts, key=lambda x: int(x) if x != "output" else 26)
        result = ", ".join(f"{k} ({counts[k]})" for k in order)
        lines += [f"Losses occurred at layers {result}. Parentheses give the number of versions.", ""]
    return lines


def previous_check(rows: list[Row]) -> list[str]:
    """Compare the aligned source and destination endpoints with the independently patched frames."""
    old = {(r["frame"], r["site"]): r for r in read_csv("rerun_stage2")
           if r["case"] == attribution.D15 and r["layer"] == "0" and r["site"] in ("term", "final")}
    aligned = 0
    errors = []
    for r in rows:
        src, dst = (json.loads(r[key]) for key in ("clean_pos", "changed_pos"))
        sites = [old[r["arm"], site] for site in ("term", "final")]
        if all(int(site["src_same"]) == src[i] and int(site["dst"]) == dst[i]
               for site, i in zip(sites, [0, -1], strict=True)):
            aligned += 1
        errors.append(abs(float(r["gap"])-float(sites[0]["gap"])))
    return ["The [earlier D15 test](wording_circuits_rerun_20261215.md) checked term recovery and "
            "compared two donors from the next frame. As a diagnostic, we checked the coordinates against its "
            "[original measurements](../../data/exploratory/wording_circuits/rerun_stage2.csv). "
            f"The source and destination indices at both the term and final token agreed for "
            f"{aligned} of {len(rows)} frames. The absolute difference in unpatched distribution gaps had "
            f"median {median(errors):.5g} and maximum {max(errors):.5g} in natural logarithm units. "
            "This diagnostic cannot change the calibration rule.", ""]


def calibration_appendix(rows: list[Row]) -> list[str]:
    lines = ["### Could the method find the known term effect?", "",
             "We implemented edge attribution patching with integrated gradients (EAP-IG), a method evaluated "
             "in [MIB](https://arxiv.org/abs/2504.13151). Each attention head or multilayer perceptron (MLP) "
             "sends an update to later computations. We scored each connection by multiplying the change in the "
             "sender by the sensitivity at the receiver. We averaged over five intermediate input mixtures. "
             "We accounted for the way Gemma rescales the combined head update. "
             "Unequal lengths use right alignment, fading the missing keys during interpolation.", "",
             "D15 has no emergency target. It uses the negative Kullback–Leibler divergence, a measure that "
             "approaches zero as the full distribution approaches the clinical distribution. We ranked signed "
             "scores averaged over all frames on positions common to every frame, including the last token of "
             "the term. The score is an estimate of a change in that measure. It is not a probability.", ""]
    if len(rows) == attribution.COUNT:
        lines.extend(previous_check(rows))
        ranking = attribution.calibration(rows)
        lines += ["| Rank | Component | Position | Mean signed score | In required region |",
                  "|---:|---|---|---:|---|"]
        for i, (value, site, layer, sender) in enumerate(ranking[:3], 1):
            qualified = site == "term" and layer <= 15
            lines.append(f"| {i} | {site_name(layer, sender)} | {site_label(site)} | {value:+.6g} | "
                         f"{'yes' if qualified else 'no'} |")
        shared = len(ranking)//(attribution.LAYERS*(attribution.WIDTH+1))
        gaps = [float(r["gap"]) for r in rows]
        highest = max(float(r["max_edge_residual"]) for r in rows)
        lines += ["", f"The {len(rows)} frames had {shared} shared positions and median distribution gap "
                  f"{num(median(gaps))}. As a numerical diagnostic we compared the sum of outgoing edge scores "
                  f"to the direct gradient at the same sender. The largest absolute difference was {highest:.4g}.", ""]
    lines += ["In the CSV, the position labels index the first dimension of the component scores. "
              "The next dimension is block number. The last has the eight heads in order, then the MLP. "
              "Negative positions count from the end with −1 at the final token. "
              "The term positions are recorded separately in the two prompts.", ""]
    return lines
