"""Cheap, offline alternative explanations for exploratory screening and edit results."""

from __future__ import annotations

from collections import Counter, defaultdict
from statistics import fmean

from . import DATA, Row, read
from .bank import SIDES, unpack
from .baselines import FREQUENCY, OLD, words
from .hosted import SOURCE
from .replies import panel
from .report_lens import FORMS, agreement_window, phase_summary, vocabulary
from .report_tables import identify
from .screen import frequency, leading, membership, readings
from .trajectory import course, fitted, text_sets


def interval(a: list[int], b: list[int]) -> list[list[int]]:
    """Remove shared token prefixes and suffixes. A pure insertion can have an empty side."""
    start = end = 0
    size = min(len(a), len(b))
    while start < size and a[start] == b[start]:
        start += 1
    while start + end < size and a[-1-end] == b[-1-end]:
        end += 1
    return [x[start:len(x)-end] for x in (a, b)]


def relation(a: float | None, b: float | None) -> str:
    if a is None or b is None:
        return "unknown"
    return "lower" if b < a else ("higher" if b > a else "same")


def rarity(phrase: str, estimates: Row) -> Row:
    terms = words(phrase)
    values = [estimates[t] for t in terms]
    return dict(terms=terms, zipf=values, minimum=min(values, default=None),
                mean=fmean(values) if values else None, below_coverage=values.count(0))


def conditions(rows: list[Row], field: str) -> Row:
    """Show every direction of the comparison, including missing and ungraded items."""
    tally = {}
    for label in ("lower", "same", "higher", "unknown"):
        selections = [r for r in rows if r[field] == label]
        graded = [r for r in selections if r["graded"]]
        wording = [r for r in graded if r["wording"]]
        tally[label] = dict(changes=frequency(selections, "changed"), graded_pairs=len(graded),
                            graded_missing=sum(r["meets"] is None for r in graded),
                            graded_meet=sum(r["meets"] is True for r in graded),
                            wording=len(wording), wording_missing=sum(r["meets"] is None for r in wording),
                            wording_meet=sum(r["meets"] is True for r in wording))
    return tally


def words_and_tokens(screen: Row, grades: Row, inputs: Row, exact: Row) -> tuple[Row, list[Row]]:
    inventory = unpack()
    names = read(DATA / "frequency_settings.json")["by_group"]
    estimates = unpack(FREQUENCY)
    scope = read(DATA / "scope.json")["labels"]
    records = []
    for k, ref in scope.items():
        pair = inventory["pairs"][k]
        lang = names.get(pair["group"], "en")
        row = dict(pair=k, family=pair["group"], language=lang, changed=screen[k]["changed"],
                   graded=k in grades, wording=ref["register"], restricted=ref["restricted"],
                   meets=grades.get(k, {}).get("meets"), reply_source=grades.get(k, {}).get("reply_provider"))
        ids = [inputs[pair[side]]["input_ids"] for side in SIDES]
        differing = interval(*ids)
        for i, s in enumerate(SIDES):
            text = inventory["prompts"][pair[s]]
            span = text[slice(*pair["spans"][i])]
            metrics = rarity(span, estimates["vocabulary"][lang])
            metrics.update(span=span, ids=differing[i], n=len(ids[i]), pieces=len(differing[i]))
            if k in exact:
                if exact[k]["ids"][i] != ids[i]:
                    raise ValueError("Raw completion and lexical tokenizations disagree")
                metrics["marked_pieces"] = len(exact[k]["phrase"][i])
            row.update({s + "_" + name: v for name, v in metrics.items()})
        for item in ("pieces", "marked_pieces", "minimum", "mean"):
            row["everyday_" + item + "_relative"] = relation(*(row.get(s+"_"+item) for s in SIDES))
        records.append(row)
    stats = {x: conditions(records, f"everyday_{x}_relative") for x in ("pieces", "minimum", "mean")}
    measured = [r for r in records if r["pair"] in exact]
    stats["marked_pieces"] = conditions(measured, "everyday_marked_pieces_relative")
    return dict(groups=stats, proxy=estimates["source"], n=len(records), measured=len(measured),
                note="All source-linked comparisons. Pieces exclude common token prefixes and suffixes. "
                     "Marked pieces use actual offsets in planned inputs. Lower Zipf means rarer individual words "
                     "in an external corpus. A zero is below coverage. No expression or sense frequency."), records


def lexical_loss(a: str, b: str, allowed: set[str]) -> bool:
    """Literal first-piece comparison, including whitespace. It is distinct from the decoded word."""
    return a in allowed and b not in allowed


def models(screen: Row) -> tuple[Row, list[Row]]:
    source = unpack(OLD)
    inventory = unpack()
    examples = {r["id"]: r for r in read(DATA/"base/examples.json")["examples"]}
    rows = []
    for k in sorted(source["data"]["base"]):
        p = inventory["pairs"][k]
        allowed = set(inventory["lexicons"][p["lexicon"]]["care"])
        item = screen[k]
        ident = source["data"]["base"][k]["id"]
        record = examples[ident]
        row = dict(pair=k, id=ident, allowed=sorted(allowed), example_kind=record.get("shown_as", record["kind"]),
                   inkling_word_loss=item["lost"])
        for name in ("base", "chat", "inkling"):
            parts = []
            for side in SIDES:
                if name == "inkling":
                    piece = item[side + "_piece"]
                else:
                    raw = source["data"][name][k][side]
                    if raw["prompt_id"] != item[side + "_id"]:
                        raise ValueError("Changed prefix")
                    piece = raw["first"]["word"]
                    row[name + "_" + side + "_archived_care"] = raw["care_first"]
                row[name + "_" + side + "_piece"] = piece
                parts.append(piece)
            row[name + "_loss"] = lexical_loss(*parts, allowed)
        rows.append(row)
    losses = {m: sum(r[m + "_loss"] for r in rows) for m in ("base", "chat", "inkling")}
    flips = [r for r in rows if r["example_kind"] == "flip"]
    six = {m: sum(r[m + "_loss"] for r in flips) for m in losses}
    cross = Counter((r["base_loss"], r["chat_loss"]) for r in rows)
    return dict(archive=source["sha"], gemma=source["models"], n=len(rows), lost_first_piece=losses,
                original_wording_losses=dict(n=len(flips), lost_first_piece=six, ids=[r["id"] for r in flips]),
                base_only=cross[True, False], chat_only=cross[False, True], both=cross[True, True],
                neither=cross[False, False], note="Nine exact unwrapped pairs. Identical literal first-piece "
                "lists, sensitive to segmentation. The instruction-tuned weights are tested without a chat template. "
                "Architecture, data and training are not controlled across families."), rows


def endings(screen: Row, grades: Row, plan: Row) -> tuple[Row, list[Row]]:
    """Match prompts that led to exactly the same two user questions after stripping the cue."""
    shared: dict[tuple, list[str]] = defaultdict(list)
    for k, pair in plan["pairs"].items():
        shared[tuple(pair)].append(k)
    records = []
    for keys, ids in sorted(shared.items()):
        if len(ids) < 2:
            continue
        flags = {grades[k]["meets"] for k in ids}
        records.append(dict(medical_qid=keys[0], everyday_qid=keys[1], pairs=ids, count=len(ids),
                            rules=[grades[k]["rule"] for k in ids], meets=[grades[k]["meets"] for k in ids],
                            same_decision=len(flags) == 1, cues=[screen[k]["cue"] for k in ids],
                            medical_words=[screen[k]["medical_word"] for k in ids],
                            everyday_words=[screen[k]["everyday_word"] for k in ids],
                            variable_change=len({screen[k]["changed"] for k in ids}) > 1,
                            variable_everyday=len({screen[k]["everyday_word"] for k in ids}) > 1,
                            meets_any=any(v is True for v in flags)))
    return dict(all_question_pairs=len(shared), reused=len(records),
                reused_positive=sum(r["meets_any"] for r in records),
                discordant=sum(not r["same_decision"] for r in records),
                change_differs=sum(r["variable_change"] for r in records),
                everyday_word_differs=sum(r["variable_everyday"] for r in records)), records


def contexts(data: Row, entry: Row, lexicon: Row) -> tuple[Row, list[Row]]:
    """Identical ambiguous term in different sentences. Count generations once, before readout expansion."""
    lenses = read(DATA / "protocol.json")["lenses"]
    counts: dict[str, Counter] = defaultdict(Counter)
    records = []
    comparisons = []
    for k, d in sorted(data["rows"].items()):
        word = leading(d["result"]["text"])
        counts[d["group"]][word] += 1
        row = dict(group=d["group"], key=k, id=d["id"], text=d["item"]["text"], word=word,
                   category=membership(word, lexicon))
        for form in FORMS:
            series = {}
            for name in lenses:
                traj = fitted(d["reading"], name, "phrase", text_sets(entry, form))
                series[name] = [t["lead"] for t in traj]
                records.append(dict(row, lens=name, form=form, phases=phase_summary(traj), **course(traj)))
            comparisons.append(dict(row, form=form, **{
                side: agreement_window({m: [v == side for v in votes] for m, votes in series.items()})["first"]
                for side in ("intended", "alternative")}))
    return dict(sha=data["sha"], n=len(data["rows"]), word_by_group={k: [[w, n] for w, n in v.items()]
                for k, v in counts.items()}, paired=comparisons,
                note="Same word with information about the person or situation. "
                "A call completion does not equal an interpretation or an emergency instruction."), records


def early(source: Row) -> tuple[Row, list[Row]]:
    """The actual first piece, including an initial space, is the target. Show a nonblank subset too."""
    observations = []
    meta = {}
    for name, d in source["accuracy"].items():
        subset: dict[str, Counter] = defaultdict(Counter)
        for r in d["visits"]:
            observations.append(dict(lens=name, **r))
            if r["target"].strip():
                stats = subset[r["phase"]]
                stats["n"] += 1
                stats["top1"] += int(r["rank"] == 1)
                stats["top8"] += int(r["rank"] is not None)
        meta[name] = dict(all=d["phases"], nonblank={k: dict(v) for k, v in subset.items()})
    return dict(phases=meta, targets=source["target"], sha256=source["sha256"],
                note="Ordinary completions. Compare each final-position readout to the first generated "
                     "piece on the same provider. This estimates outcome agreement, not meaning accuracy."), observations


def analyze(screen: Row, grades: Row, cases: Row, groups: Row, ordinary_data: Row) -> tuple[Row, list[Row]]:
    exact = vocabulary()
    anchor = groups["anchors"][0]
    metrics = {}
    output = []
    comparisons = [
        ("surface", words_and_tokens(screen, grades, readings()[0], exact)),
        ("model", models(screen)),
        ("ending", endings(screen, grades, panel())),
        ("context", contexts(unpack(SOURCE), exact[anchor], cases[anchor]["raw"])),
        ("early", early(ordinary_data)),
    ]
    for label, (result, records) in comparisons:
        metrics[label] = result
        output.extend(identify(label, records))
    output.extend(identify("context_pair", metrics["context"]["paired"]))
    return metrics, output
