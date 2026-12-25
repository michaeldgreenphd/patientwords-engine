"""Sparse hosted lens records, transitions, phase summaries and one plot-ready dataset."""

from __future__ import annotations

from . import DATA, Row, place, read
from .bank import SIDES
from .depth import POSITIONS
from .hosted import PLAN, combined
from .stopped import lexicon
from .trajectory import course, first_twice, fitted, text_sets

FORMS = ("exact", "widened")


def vocabulary() -> Row:
    return lexicon()[0]


def strongest(qualifying: list[str], grades: Row, anchor: str) -> str:
    if not qualifying:
        return anchor
    if any(not grades[k]["meets"] or grades[k]["smaller_drop"] is None for k in qualifying):
        raise ValueError("Expected cases meeting both thresholds")
    return min(qualifying, key=lambda k: (-grades[k]["smaller_drop"], k))


def phase_summary(points: list[Row]) -> Row:
    if [r["visit"] for r in points] != list(range(48)):
        raise ValueError("Missing observation")
    summary: Row = {}
    for r in points:
        d = summary.setdefault(r["phase"], dict(intended=0, alternative=0, unresolved=0, visits=0,
                                                bound_intended=0, bound_alternative=0, bound_unresolved=0))
        d["visits"] += 1
        d[r["lead"] or "unresolved"] += 1
        d["bound_" + (r["bound_lead"] or "unresolved")] += 1
    return summary


def agreement_window(votes: dict[str, list[bool]]) -> Row:
    """Same two or more lenses must agree at both adjacent visits, including across a pass boundary."""
    if len(votes) != 3 or any(len(r) != 48 for r in votes.values()):
        raise ValueError("Incomplete votes")
    support = [{lens for lens, row in votes.items() if row[i]} for i in range(48)]
    starts = [i for i in range(47) if len(support[i] & support[i+1]) >= 2]
    first = starts[0] if starts else None
    return dict(first=first, phase=place(first)[0] if first is not None else None,
                agreement=sorted(support[first] & support[first+1]) if first is not None else [],
                first_by_lens={lens: first_twice(row) for lens, row in votes.items()},
                windows=starts, end=sorted(support[-1]),
                within_phase=sorted({place(i)[0] for i in starts if place(i)[0] == place(i+1)[0]}),
                crossing=[i for i in starts if place(i)[0] != place(i+1)[0]])


def sequence(intended: list[int], alternative: list[int]) -> Row:
    """Union of qualifying two-visit windows. Do not extend a lead across any gap."""
    slots: list[str | None] = [None] * 48
    for label, starts in (("intended", intended), ("alternative", alternative)):
        for start in starts:
            if not 0 <= start < 47:
                raise ValueError("Invalid two-visit window")
            for i in (start, start+1):
                if slots[i] not in (None, label):
                    raise ValueError("Opposite majorities at one visit")
                slots[i] = label
    intervals: list[Row] = []
    changes = []
    for i, value in enumerate(slots):
        if value is None:
            continue
        if intervals and intervals[-1]["leader"] == value and intervals[-1]["end"] == i-1:
            intervals[-1]["end"] = i
            continue
        if intervals and intervals[-1]["leader"] != value:
            end = intervals[-1]["end"]
            changes.append(dict(from_visit=end, to_visit=i, winner=value, adjacent=end+1 == i))
        intervals.append(dict(start=i, end=i, leader=value))
    return dict(intervals=intervals, changes=changes, covered=48-slots.count(None))


def paired_display(series: list[Row]) -> list[Row]:
    """Describe lead timing without selecting a favorable lens, side, position or form."""
    groups: dict[tuple, dict[tuple, list[Row]]] = {}
    keys = ("pair", "task", "site", "form")
    lenses = read(DATA / "protocol.json")["lenses"]
    for r in series:
        cell = groups.setdefault(tuple(r[k] for k in keys), {})
        label = (r["lens"], r["side"])
        if label in cell or [p["visit"] for p in r["points"]] != list(range(48)):
            raise ValueError("Duplicate series or misaligned visits")
        cell[label] = r["points"]
    out = []
    for where, group in sorted(groups.items()):
        if set(group) != {(lens, side) for lens in lenses for side in SIDES}:
            raise ValueError("Incomplete visit comparison")
        row = dict(zip(keys, where, strict=True))
        for role in SIDES:
            for i, target in enumerate(("intended", "alternative")):
                label = role+"_"+target
                row[label] = agreement_window({m: [p["lead"] == target for p in group[m, role]] for m in lenses})
                seen = agreement_window({m: [p["seen"][i] for p in group[m, role]] for m in lenses})
                row[label]["first_seen"] = seen["first"]
            row[role+"_sequence"] = sequence(row[role+"_intended"]["windows"],
                                             row[role+"_alternative"]["windows"])
        for label, field in (("opposed", "lead"), ("opposed_bounded", "bound_lead")):
            row[label] = agreement_window({
                m: [a[field] == "intended" and b[field] == "alternative"
                    for a, b in zip(group[m, "medical"], group[m, "everyday"], strict=True)]
                for m in lenses})
        row["alternative_bounded"] = agreement_window({
            m: [p["bound_lead"] == "alternative" for p in group[m, "everyday"]] for m in lenses})
        out.append(row)
    return out


def by_pass(rows: list[Row], groups: Row) -> dict[str, Row]:
    """Count first and later windows separately. A case can contribute to several later passes."""
    phases = ["before", "pass1", "pass2", "pass3", "after"]
    records: dict[str, Row] = {}
    for population in ("qualifying", "restricted", "threshold_controls", "all_threshold"):
        members = set(groups[population])
        if not members:
            continue
        cells: Row = {}
        for task in ("questions", "raw"):
            for site in POSITIONS:
                for form in FORMS:
                    selected = [r for r in rows if r["pair"] in members and r["task"] == task
                                and r["site"] == site and r["form"] == form]
                    if len(selected) != len(members) or {r["pair"] for r in selected} != members:
                        raise ValueError("Incomplete timing table")
                    table: Row = {}
                    for role in ("medical_intended", "everyday_intended", "everyday_alternative",
                                 "alternative_bounded", "opposed", "opposed_bounded"):
                        values = [r[role] for r in selected]
                        first = {p: sum(v["phase"] == p for v in values) for p in phases}
                        first["unresolved"] = sum(v["first"] is None for v in values)
                        if sum(first.values()) != len(values):
                            raise ValueError("Unknown first visit")
                        table[role] = dict(first=first, n=len(values),
                                           within={p: sum(p in v["within_phase"] for v in values) for p in phases},
                                           at_end=sum(len(v["end"]) >= 2 for v in values),
                                           joint_end_window=sum(46 in v["windows"] for v in values),
                                           cross_phase=sum(bool(v["crossing"]) for v in values))
                    cells["/".join((task, site, form))] = table
        records[population] = cells
    return records


def plot(series: list[Row], pair: str, case: Row, fallback: bool) -> Row:
    """No imputation. Arrays give the two observed masses in visit order."""
    wanted = [r for r in series if r["pair"] == pair and r["task"] == "raw" and r["site"] == "phrase"]
    values = {}
    for r in wanted:
        key = f'{r["lens"]}/{r["form"]}/{r["side"]}'
        if key in values:
            raise ValueError("Repeated plot series")
        points = r["points"]
        if len(points) != 48:
            raise ValueError("Incomplete plot series")
        values[key] = dict(intended=[p["mass"][0] for p in points],
                           alternative=[p["mass"][1] for p in points])
    if len(values) != 3*len(FORMS)*len(SIDES):
        raise ValueError("Missing plot lens or condition")
    wrapped = [r for r in series if r["pair"] == pair and r["task"] == "questions" and r["site"] == "phrase"]
    questions = {}
    for r in wrapped:
        key = f'{r["lens"]}/{r["form"]}/{r["side"]}'
        if key in questions or key not in values or len(r["points"]) != 48:
            raise ValueError("Duplicate or unaligned question series")
        questions[key] = dict(intended=[p["mass"][0] for p in r["points"]],
                              alternative=[p["mass"][1] for p in r["points"]])
    if questions.keys() != values.keys():
        raise ValueError("Missing question series")
    return dict(status="exploratory", pair=pair, fallback_anchor=fallback, site="phrase",
                note="Series uses unwrapped prompts. Question series uses the one-turn chat template. "
                     "Last piece of marked expression. Sum of listed top-eight probabilities. "
                     "Zero is below display or zero. Null marks an empty eligible token set. Exact uses whole-token "
                     "forms. Widened adds first pieces with at least four letters. Each array has 48 visits, zero based.",
                prompts=dict(zip(SIDES, case["raw"]["prompts"][:2], strict=True)),
                terms=dict(zip(SIDES, case["terms"][:2], strict=True)),
                meanings=dict(zip(("intended", "alternative"), case["meanings"], strict=True)),
                boundaries=[0, 6, 18, 30, 42, 48], intervals="left inclusive, right exclusive",
                visit=list(range(48)), layer=[place(i)[1] for i in range(48)],
                phase=[place(i)[0] for i in range(48)], series=values, question_series=questions,
                questions=dict(zip(SIDES, case["questions"]["prompts"][:2], strict=True)) if "questions" in case else None)


def compute(cases: dict[str, Row], vocabulary_table: Row, table: Row, links: list[Row]) -> list[Row]:
    records = []
    for link in links:
        k, ident = link["pair"], link["key"]
        obs = table[ident]
        vocab = vocabulary_table[k]
        arm = SIDES.index(link["side"])
        token = obs["positions"][0]
        prepared = vocab if link["task"] == "raw" else vocab.get("questions", vocab)
        if (obs["ids"] != prepared["ids"][arm] or token-len(obs["ids"]) != prepared["phrase"][arm][-1]
                or obs["positions"][1] != len(obs["ids"])-1):
            raise ValueError("Unmatched tokenization or readout site")
        for name in read(DATA / "protocol.json")["lenses"]:
            for site in POSITIONS:
                for form in FORMS:
                    words = text_sets(vocab, form)
                    points = fitted(obs, name, site, words)
                    source = (obs["end_source"] if name == "LOGIT_LENS" and site == "last"
                              and "end_source" in obs else obs["source"])
                    position = obs["positions"][POSITIONS.index(site)]
                    row = dict(link, term=cases[k]["term"], piece=obs["tokens"][position], token_position=position,
                               phrase_piece=obs["tokens"][token], phrase_position=token,
                               lens=name, site=site, form=form, source=source, words=[sorted(s) for s in words],
                               phases=phase_summary(points), points=points, **course(points))
                    records.append(row)
    if len(records) != len(cases)*len(SIDES)*2*3*len(POSITIONS)*len(FORMS):
        raise ValueError("Missing panel")
    return records


def analyze(cases: dict[str, Row], figure_key: str, fallback: bool) -> tuple[Row, list[Row], Row]:
    source = combined()
    vocab, meta = lexicon()
    data = compute(cases, vocab, source["table"], read(PLAN)["links"])
    figure = plot(data, figure_key, cases[figure_key], fallback)
    short = [{key: v for key, v in r.items() if key != "points"} for r in data]
    return dict(series=data, incidental_checks=source["incidental_checks"], tokenizer=meta), short, figure
