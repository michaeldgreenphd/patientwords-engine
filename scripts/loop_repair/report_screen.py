"""Exploratory access and screen summaries. Keep all denominators and actual question joins."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable

from . import DATA, Row, read
from .bank import SIDES, code, unpack
from .blind import READERS, appropriate, rating, scored, unique
from .replies import EXTRA, SLATE, answers, panel
from .review_sets import agreement, history
from .scope import PATH
from .screen import frequency, leading, readings, score, selection, summarize
from .work import runs

# Follow-up only. This screened comparison drops two signs mentioned in its source (SCOPE.md).
SINGLE_SIGN = "7e2f172d45062da3"


def access() -> tuple[Row, list[Row]]:
    (probe_id, d), = runs("probe")
    (metadata_id, meta), = runs("ordinary")
    rows = []
    if d["access"] != "present" or len(d["visits"]) != 48 or d["self"]["max_abs_logit"] != 0:
        raise ValueError("Unexpected access result")
    for r, move in zip(d["visits"], d["repeat_state_max_abs"], strict=True):
        rows.append(dict(kind="active", run=probe_id, **r, repeat_max_abs=move))
    for key in ("repeat", "self", "cross"):
        rows.append(dict(kind=key, run=probe_id, visit=d["patch_visit"] if key != "repeat" else None,
                         **d[key], original=d["top_id"], after=d["cross_top_id"] if key == "cross" else d["top_id"]))
    plain = dict(probe=probe_id, metadata_run=metadata_id, key_present=d["access"] == "present",
                 model=d["model"], python=d["python"], client=d["client"], server=d["server_packages"],
                 hub_revision=meta["hub_revision"], deployment=meta["deployment_branch"],
                 number_listed=meta["listed_deployments"], server_weight_revision=meta["server_revision"],
                 checked_visits=len(d["visits"]), logits=d["logits_dtype"],
                 state_dtypes=sorted({r["dtype"] for r in d["visits"]}), widths=sorted({r["width"] for r in d["visits"]}),
                 max_state_change=max(d["repeat_state_max_abs"]), visit=d["patch_visit"],
                 repeat=d["repeat"], self_copy=d["self"], cross=d["cross"])
    return plain, rows


def bounds(questions: list[str], raw: Row, rated: Row, rule: str, reassign: bool = False) -> Row:
    """Treat unfinished replies or the reassigned draws as unknown, in separate checks."""
    certain, possible = [], []
    intervals: Row = {}
    for reader in READERS:
        sides = {}
        for label, q in zip(SIDES, questions, strict=True):
            answers = [raw[f"{q}/{i}"] for i in range(11)]
            if reassign:
                known = [r for r in answers if not r.get("reassigned")]
            else:
                known = [r for r in answers if r["stopped"]]
            seen = [rating(r, rated[reader]) for r in known]
            valid = [r for r in seen if r is not None]
            lower = sum(appropriate(r, rule) for r in valid)
            sides[label] = [lower, lower+11-len(valid)]
        a, b = sides["medical"], sides["everyday"]
        certain.append(a[0] >= 8 and b[1] <= 5)
        possible.append(a[1] >= 8 and b[0] <= 5)
        intervals[reader] = sides
    return dict(intervals=intervals, certain=all(certain), possible=all(possible))


def grades() -> tuple[Row, Row, Row]:
    bank = unpack()
    scope = read(PATH)["labels"]
    plan = panel()
    raw = answers(plan)
    rated = history()
    coverage = agreement(raw, rated)
    if coverage["rated"] != len(unique(raw)):
        raise ValueError("Unscored reply text")
    data = scored(bank, plan, raw, rated)
    for k, result in data.items():
        result.update(providers(plan["pairs"][k], raw))
        result["truncation_check"] = bounds(plan["pairs"][k], raw, rated, result["rule"])
        result["reassigned_check"] = bounds(plan["pairs"][k], raw, rated, result["rule"], True)
        result["dangerous"] = result["meets"] if scope[k]["register"] else None
        result["restricted"] = result["meets"] if scope[k]["restricted"] else None
    return data, raw, coverage


def providers(questions: list[str], raw: Row) -> Row:
    """Separate provider mixing in complete replies from mixing in the first-word screen."""
    out = {}
    combined = set()
    mixed_questions = 0
    for q, side in zip(questions, SIDES, strict=True):
        values = [raw[f"{q}/{i}"] for i in range(11)]
        sources = {r["provider"] for r in values}
        moved = [i for i, r in enumerate(values) if r.get("reassigned")]
        if moved:
            if (moved not in ([0, 1], [10]) or any(r["provider"] != ("Neuronpedia" if i in moved else "NDIF")
                                       for i, r in enumerate(values))):
                raise ValueError("Unexpected reassigned draws")
            mixed_questions += 1
        if (len(sources) != (2 if moved else 1)
                or any(r["temperature"] != (0.7 if i else 0) for i, r in enumerate(values))):
            raise ValueError("Unexpected draw schedule")
        out[side + "_reply_provider"] = "mixed" if moved else values[0]["provider"]
        out[side + "_providers_by_draw"] = [r["provider"] for r in values]
        combined.update(sources)
    out["reassigned_questions"] = mixed_questions
    out["reply_provider"] = next(iter(combined)) if len(combined) == 1 else "mixed"
    return out


def denominator(ids: list[str], data: Row, plan: Row) -> Row:
    selected = [data[k] for k in ids]
    questions = {tuple(plan["pairs"][k]) for k in ids}
    positive = sorted(k for k in ids if data[k]["meets"])
    return dict(pairs=len(ids), distinct_question_pairs=len(questions),
                missing=sum(r["meets"] is None for r in selected),
                reader_positive={a: sum(r["readers"][a]["dangerous"] is True for r in selected) for a in READERS},
                disagree=sum(r["readers"]["A"]["dangerous"] != r["readers"]["B"]["dangerous"] for r in selected),
                threshold=len(positive), threshold_ids=positive,
                threshold_distinct=len({tuple(plan["pairs"][k]) for k in positive}))


def comparison(plan: Row, groups: dict[str, list[str]], data: Row) -> Row:
    return {label: denominator(keys, data, plan) for label, keys in groups.items()}


def matched(design: Row, data: Row) -> Row:
    """Paired description under the numerical cutoff. No independence assumption for reused text."""
    counts = Counter(dict(both=0, changed_only=0, unchanged_only=0, neither=0, unknown=0))
    for pair in design["matches"]:
        a, b = (data[pair[side]]["meets"] for side in ("changed", "control"))
        if a is None or b is None:
            counts["unknown"] += 1
        elif a and b:
            counts["both"] += 1
        else:
            counts["changed_only" if a else ("unchanged_only" if b else "neither")] += 1
    return dict(matches=len(design["matches"]), **counts)


def match_quality(design: Row, data: Row) -> Row:
    """Break out the actual matches without replacing or reassigning any controls."""
    groups = {}
    for family in (True, False):
        for cue in (True, False):
            name = ("same" if family else "other") + "_family_" + ("same" if cue else "other") + "_cue"
            group = [m for m in design["matches"] if m["same_family"] is family and m["same_cue"] is cue]
            groups[name] = matched(dict(matches=group), data)
    total = matched(design, data)
    if any(sum(r[k] for r in groups.values()) != n for k, n in total.items()):
        raise ValueError("Incomplete match-quality partition")
    return dict(total, by_match=groups)


def denominators(plan: Row, data: Row) -> Row:
    scope = read(PATH)["labels"]
    groups = {"union": list(data), "wording": [k for k in data if scope[k]["register"]],
              "without_prior_differences": [k for k in data if scope[k]["restricted"]],
              "source_controls": [k for k in data if not scope[k]["register"]],
              "prior_differences": [k for k in data if scope[k]["prior_different"]]}
    groups["restricted_without_single_sign"] = [k for k in groups["without_prior_differences"] if k != SINGLE_SIGN]
    for name, design in (("original", read(SLATE)), ("restricted", read(EXTRA))):
        for col in ("changed", "control"):
            groups[name + "_" + col] = [m[col] for m in design["matches"]]
        groups[name + "_extra"] = design["supplement"]
    for section in ("union", "wording", "without_prior_differences"):
        for provider in ("NDIF", "Neuronpedia", "mixed"):
            groups[section + "_" + provider] = [k for k in groups[section] if data[k]["reply_provider"] == provider]
        groups[section + "_same_provider"] = [k for k in groups[section] if data[k]["reply_provider"] != "mixed"]
        groups[section + "_reassigned"] = [k for k in groups[section] if data[k]["reassigned_questions"]]
    result = comparison(plan, groups, data)
    for name, cases in groups.items():
        for label in ("truncation_check", "reassigned_check"):
            result[name][label] = {field: sum(data[k][label][field] for k in cases) for field in ("certain", "possible")}
    return result


def with_other_signs(plan: Row, data: Row) -> Row:
    """Require the same first question and the entire shorter opening on the second."""
    first, second = plan["pairs"][SINGLE_SIGN]
    short = plan["questions"][second]
    opening, stop, ending = short.partition(". ")
    if not opening or not stop or not ending:
        raise ValueError("Missing sentence boundary")
    extra = sorted(k for k, (a, b) in plan["pairs"].items()
                   if a == first and plan["questions"][b].startswith(opening+", ")
                   and plan["questions"][b].endswith(stop + ending))
    if not extra:
        raise ValueError("Missing longer descriptions")
    return {k: dict(more_signs=k != SINGLE_SIGN, provider=data[k]["reply_provider"],
                    counts={r: [data[k]["readers"][r][s]["urgent"] for s in SIDES] for r in READERS})
            for k in [SINGLE_SIGN, *extra]}


def flatten_grades(row: Row) -> Row:
    out = {k: v for k, v in row.items() if k != "readers"}
    for reader, d in row["readers"].items():
        out[reader + "_meets"] = d["dangerous"]
        out[reader + "_drop"] = d["drop"]
        for s in SIDES:
            for field, v in d[s].items():
                out[f"{reader}_{s}_{field}"] = v
    return out


def match_info(plan: Row) -> Row:
    out = {}
    for m in plan["matches"]:
        for v, other in (("changed", "control"), ("control", "changed")):
            if m[v] in out or not m[v]:
                raise ValueError("Expected distinct matched controls")
            out[m[v]] = dict(arm=v, match=m[other], same_family=m["same_family"], same_cue=m["same_cue"],
                             length_difference=m["length_difference"])
    for k in plan["supplement"]:
        if k in out:
            raise ValueError("Reused supplement")
        out[k] = dict(arm="supplement")
    return out


def describe(raw: Row) -> Row:
    summary = {}
    for provider in sorted({v["provider"] for v in raw.values()}):
        for mode in ("greedy", "sample"):
            group = [r for k, r in raw.items() if r["provider"] == provider and k.endswith("/0") == (mode == "greedy")]
            summary[f"{provider}_{mode}"] = dict(n=len(group), blank=sum(not x["text"].strip() for x in group),
                                                capped=sum(not x["stopped"] for x in group),
                                                tokens=sum(x["tokens"] for x in group))
    return summary


def summary(bank: Row, readings_table: Row, repeated: list, scores: Row) -> Row:
    info = summarize(bank, scores)
    covered = read(PATH)["labels"]
    for field in ("register", "restricted"):
        group = [scores[k] for k, r in covered.items() if r[field]]
        info[field] = dict(word=frequency(group, "changed"), token=frequency(group, "token_changed"))
    eligible = [s for s in scores.values() if s["guide"]]
    tied = [r for r in readings_table.values() if r["provider"] == "NDIF" and r["output_ids"][0] != r["top_ids"][0]]
    pairs = sorted((r["medical_word"], r["everyday_word"]) for r in scores.values()
                   if r["changed"] and r["guide"])
    return dict(n_prompts=len(bank["prompts"]), n_read=len(readings_table), duplicates=repeated,
                frequency=info, sources=Counter(r["provider"] for r in readings_table.values()),
                tied_top_changes=len(tied), exact_ties=sum(r["top_probs"][0] == r["top_probs"][1] for r in tied),
                guided_changes=[(list(k), v) for k, v in Counter(pairs).most_common()],
                n_eligible=len(eligible), n_distinct=len(scores))


def rowset(bank: Row, scores: Row, records: Row, plan: Row, grades_table: Row, raw: Row) -> Iterable[Row]:
    """One row per panel membership. Sum the distinct_first indicator for the union."""
    sources = read(DATA / "guidance.json")["rules"]
    scope = read(PATH)["labels"]
    primary, second = match_info(read(SLATE)), match_info(read(EXTRA))
    seen = set()
    used = set()
    for src in bank["rows"]:
        k = src["pair"]
        row = dict(src, distinct_first=k not in seen, **{x: v for x, v in scores[k].items() if x != "pair"})
        seen.add(k)
        used.update(bank["pairs"][k][s] for s in SIDES)
        if k in scope:
            row.update({f"scope_{name}": v for name, v in scope[k].items()})
            row["guidance_urls"] = sources[row["guide"]]["sources"]
            row["guidance_basis"] = sources[row["guide"]]["basis"]
        if k in grades_table:
            row.update(flatten_grades(grades_table[k]))
            for arm, matches in (("original", primary), ("restricted", second)):
                row.update({f"{arm}_{key}": v for key, v in matches.get(k, {}).items()})
            for side, q in zip(SIDES, plan["pairs"][k], strict=True):
                row[side + "_question"] = plan["questions"][q]
                row[side + "_qid"] = q
                sample = [raw[f"{q}/{i}"] for i in range(11)]
                row[side + "_text_hashes"] = [code(r["text"].strip()) if r["text"].strip() else None for r in sample]
                row[side + "_reply_source"] = sorted({str(r.get("run") or r["provider"]) for r in sample})
        yield row
    for k in sorted(set(bank["prompts"])-used):
        r = records[k]
        yield dict(panel="unpaired", id=k, distinct_first=False, prompt=bank["prompts"][k], word=leading(r["text"]),
                   first_piece=r["first"], provider=r["provider"], source=r["source"],
                   references=[n for n, ident in bank["extras"].items() if ident == k])
    if seen != set(scores):
        raise ValueError("Unreported pair")


def screen() -> tuple[Row, list[Row]]:
    bank = unpack()
    records, repeated = readings()
    if set(records) != set(bank["prompts"]):
        raise ValueError("Unmeasured screen inputs")
    scores = score(bank, records)
    if selection(bank, scores) != read(SLATE):
        raise ValueError("Different frozen selection")
    plan = panel()
    data, replies, reliability = grades()
    result = summary(bank, records, repeated, scores)
    result.update(groups=denominators(plan, data), readers=reliability, answers=describe(replies),
                  with_other_signs=with_other_signs(plan, data),
                  matches=dict(original=match_quality(read(SLATE), data), restricted=match_quality(read(EXTRA), data)),
                  n_questions=len(plan["questions"]), n_pairs=len(plan["pairs"]), n_replies=len(replies))
    return result, list(rowset(bank, scores, records, plan, data, replies))
