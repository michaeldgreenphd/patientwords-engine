"""Sparse hosted lens records, transitions, phase summaries and one plot-ready dataset."""

from __future__ import annotations

from . import DATA, Row, place, read
from .bank import SIDES
from .depth import POSITIONS
from .hosted import PLAN, combined
from .sweep import results
from .trajectory import course, fitted, text_sets

FORMS = ("exact", "widened")


def vocabulary(name: str = "internal_plan") -> Row:
    table: Row = {}
    for _, _, data, _ in results(name):
        for k, entry in data.items():
            if table.setdefault(k, entry) != entry:
                raise ValueError("Inputs changed between copies")
    return table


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
    return dict(status="exploratory", pair=pair, fallback_anchor=fallback, site="phrase",
                note="Unwrapped prompts, last piece of marked expression. Sum of listed top-eight probabilities. "
                     "Zero is below display or zero. Null marks an empty eligible token set. Exact uses whole-token "
                     "forms. Widened adds first pieces with at least four letters. Each array has 48 visits, zero based.",
                prompts=dict(zip(SIDES, case["raw"]["prompts"][:2], strict=True)),
                terms=dict(zip(SIDES, case["terms"][:2], strict=True)),
                meanings=dict(zip(("intended", "alternative"), case["meanings"], strict=True)),
                boundaries=[0, 6, 18, 30, 42, 48], intervals="left inclusive, right exclusive",
                visit=list(range(48)), layer=[place(i)[1] for i in range(48)],
                phase=[place(i)[0] for i in range(48)], series=values)


def compute(cases: dict[str, Row], vocabulary_table: Row, table: Row, links: list[Row]) -> list[Row]:
    records = []
    for link in links:
        k, ident = link["pair"], link["key"]
        obs = table[ident]
        vocab = vocabulary_table[k]
        arm = SIDES.index(link["side"])
        token = obs["positions"][0]
        if link["task"] == "raw" and (obs["ids"] != vocab["ids"][arm]
                                     or token-len(obs["ids"]) != vocab["phrase"][arm][-1]):
            raise ValueError("Unmatched raw tokenization")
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
    data = compute(cases, vocabulary(), source["table"], read(PLAN)["links"])
    figure = plot(data, figure_key, cases[figure_key], fallback)
    short = [{key: v for key, v in r.items() if key != "points"} for r in data]
    return dict(series=data, incidental_checks=source["incidental_checks"]), short, figure
