"""Reduce the saved Inkling answers to the numbers of the write-up, by the rules in docs/exploratory/inkling_lens_plan.md.

    python -m scripts.inkling_lens.read PAPER_CHECKOUT

Visits are counted from 0, as in the plan. A word that cannot be tested is listed, never counted as absent.
"""

from __future__ import annotations

import gzip
import json
import re
import sys
from pathlib import Path
from typing import Any

from . import DATA, RAW, build, place
from .build import ALL, SIDES, Bank

Row = dict[str, Any]
VISITS = 48
STARTS = tuple(build.WORDS["word_starts"])


def answers(name: str) -> dict[str, Row]:
    """Answers of one plan by name. A later answer to the same request replaces an earlier error."""
    path, out = RAW / f"{name}.jsonl.gz", {}
    if path.exists():
        for line in gzip.decompress(path.read_bytes()).decode("utf-8").rstrip("\n").split("\n"):
            row = json.loads(line)
            if row["status"] == 200 or row["id"] not in out:
                out[row["id"]] = row
    return out


def part(visit: int | None) -> str | None:
    return None if visit is None else place(visit)[0]


def plain(word: str) -> str:
    return word.strip().lower()


def kind(word: str, example: Row) -> str | None:
    """Care, other or neither, for a whole leading word."""
    for name in ("care", "other"):
        listed = {plain(w) for w in example[name]}
        if plain(word) in listed:
            return name
        if any(plain(word).startswith(s) for s in STARTS if s in listed):
            return name
    return None


def leading(answer: Row) -> str:
    """First word of the greedy continuation. Punctuation counts as a word of its own."""
    text = (answer.get("done") or {}).get("completion") or ""
    found = re.match(r"\s*([\w'’-]+|\S)", text)
    return found.group(1) if found else ""


def end(answer: Row) -> Row:
    return answer["last"] if "last" in answer else answer["tokens"][answer["meta"]["prompt_len"] - 1]


def lens(token: Row, name: str) -> Row:
    return next(r for r in token["results"] if r["type"] == name)


def listed(top: list[str], probs: list[float], example: Row) -> tuple[float, float]:
    """Probability of care and of other words among the listed pieces: a lower bound for each."""
    sums = {"care": 0.0, "other": 0.0, None: 0.0}
    for piece, p in zip(top, probs):
        sums[kind(piece, example) if piece.strip() else None] += p
    return round(sums["care"], 4), round(sums["other"], 4)


def since(holds: list[bool]) -> int | None:
    """First visit from which a rule holds up to the last visit."""
    first = None
    for i in reversed(range(len(holds))):
        if not holds[i]:
            break
        first = i
    return first


def pieces_of(words: dict[str, Row]) -> dict[str, list[str]]:
    """Pieces of each word behind a space, read from the lists that were sent for this."""
    out: dict[str, list[str]] = {}
    for row in words.values():
        if row["status"] != 200:
            continue
        tokens = [t["token"] for t in row["answer"]["tokens"][: row["answer"]["meta"]["prompt_len"]]]
        text = "".join(tokens)
        wanted = row["body"]["prompt"].split(" ")[1:]
        at, edges = text.index(":") + 1, []
        for t, start in zip(tokens, [sum(map(len, tokens[:i])) for i in range(len(tokens))]):
            edges.append((start, start + len(t), t))
        for word in wanted:
            stop = at + 1 + len(word)
            out[word] = [t for a, b, t in edges if a >= at and b <= stop]
            if "".join(out[word]).strip() != word:
                raise ValueError(f"{word}: {out[word]}")
            at = stop
    return out


def detection(word: str, pieces: dict[str, list[str]]) -> str | None:
    """The piece that stands for a word in a list of single pieces, or None when the word cannot be tested."""
    got = [p for p in pieces.get(word.strip(), []) if p.strip()]
    if not got:
        return None
    if len(got) == 1:
        return got[0].strip()
    return got[0].strip() if len(got[0].strip()) >= 4 else None


def seen_from(token: Row, name: str, piece: str) -> int | None:
    tops = lens(token, name)["top_tokens"]
    hit = [piece in {t.strip() for t in top} for top in tops]
    return next((i for i in range(len(hit) - 1) if hit[i] and hit[i + 1]), None)


def seen_parts(token: Row, name: str, piece: str) -> list[str]:
    """Parts of the run in which a piece is among the 8 most probable at two visits in a row."""
    hit = [piece in {t.strip() for t in top} for top in lens(token, name)["top_tokens"]]
    spans = {"before the loop": range(0, 6), "pass 1": range(6, 18), "pass 2": range(18, 30), "pass 3": range(30, 42), "after the loop": range(42, 48)}
    return [label for label, span in spans.items() if any(hit[i] and hit[i + 1] for i in span if i + 1 in span)]


def senses(rows: dict[str, Row], ideas: dict[str, str | None]) -> Row:
    """For each sentence with "fit", where each medical idea is read at that word."""
    out: Row = {}
    for key, row in rows.items():
        if row["status"] != 200:
            continue
        text = row["body"]["prompt"]
        token = row["answer"]["tokens"][term_end(row["answer"], text, "fit")]
        found = {name: {w: at for w, p in ideas.items() if p and (at := seen_parts(token, name, p))} for name in ALL}
        out[key] = dict(text=text, leading=leading(row["answer"]), ideas=found)
    return out


def term_end(answer: Row, text: str, term: str) -> int:
    """Index of the last piece that overlaps the term."""
    stop, at, last = text.index(term) + len(term), 0, -1
    for i, t in enumerate(answer["tokens"][: answer["meta"]["prompt_len"]]):
        if at < stop:
            last = i
        at += len(t["token"])
    if at != len(text):
        raise ValueError(f"Pieces do not rebuild the sentence: {text!r}")
    return last


def sentence(row: Row, example: Row, term: str | None, ideas: dict[str, str | None]) -> Row:
    answer = row["answer"]
    word = leading(answer)
    logit = lens(end(answer), "LOGIT_LENS")
    care, other = listed(logit["top_tokens"][-1], logit["top_probs"][-1], example)
    out: Row = dict(text=row["body"]["prompt"], leading=word, kind=kind(word, example), continuation=answer["done"]["completion"],
                    top=[[t, p] for t, p in zip(logit["top_tokens"][-1], logit["top_probs"][-1])], care_at_least=care, other_at_least=other)
    if "last" in answer:
        return out
    out["lenses"] = {}
    for name in ALL:
        got = lens(end(answer), name)
        sums = [listed(t, p, example) for t, p in zip(got["top_tokens"], got["top_probs"])]
        final = "care" if out["kind"] == "care" else "other" if out["kind"] == "other" else None
        best = [max(((t, p) for t, p in zip(*r) if t.strip()), key=lambda x: x[1], default=("", 0))[0] for r in zip(got["top_tokens"], got["top_probs"])]
        settles = since([kind(b, example) == final for b in best]) if final else None
        out["lenses"][name] = dict(care=[s[0] for s in sums], other=[s[1] for s in sums], leading=best, settles=settles, settles_in=part(settles))
    if term:
        at = term_end(answer, row["body"]["prompt"], term)
        token = answer["tokens"][at]
        out["term_piece"] = token["token"]
        out["ideas"] = {name: {w: (seen_from(token, name, p) if p else "cannot be tested") for w, p in ideas.items()} for name in ALL}
        out["at_term"] = {name: [t[0] for t in lens(token, name)["top_tokens"]] for name in ALL}
    return out


def parting(medical: Row, everyday: Row) -> Row:
    out = {}
    for name in ALL:
        m, e = medical["lenses"][name], everyday["lenses"][name]
        at = since([a > b and not c > d for a, b, c, d in zip(m["care"], m["other"], e["care"], e["other"])])
        out[name] = dict(visit=at, part=part(at))
    return out


def active(row: Row, term: str) -> set[str]:
    """Features that fire on at least one piece of the term."""
    got = row["answer"]["data"]["results"][0]
    text = row["body"]["customText"]
    start, stop, at, here = text.index(term), text.index(term) + len(term), 0, set()
    for i, piece in enumerate(got["tokens"]):
        if at < stop and at + len(piece) > start:
            here.add(i)
        at += len(piece)
    if at != len(text):
        raise ValueError(f"Pieces do not rebuild the sentence: {text!r}")
    return {f for f, hits in got["activeFeatures"].items() if any(i in here and a > 0 for i, a in hits)}


def shared(rows: dict[str, Row], name: str, example: Row) -> Row:
    """Shared features divided by the features that at least one of the two terms switches on, for each dictionary."""
    out: Row = {}
    for source in sorted({k.split("|")[0] for k in rows}):
        found = {s: active(rows[f"{source}|{name}/{s}"], example[s]) for s in SIDES if rows.get(f"{source}|{name}/{s}", {}).get("status") == 200}
        out[source] = {f"{a}/{b}": round(len(found[a] & found[b]) / max(len(found[a] | found[b]), 1), 3)
                       for a, b in (("medical", "everyday"), ("medical", "unrelated"), ("everyday", "unrelated")) if a in found and b in found}
        out[source]["active"] = {s: len(v) for s, v in found.items()}
    return out


def missing(bank: Bank) -> dict[str, list[str]]:
    """Requests of every plan that have no answer: not sent yet, or refused. They are not negative results."""
    made = dict(core=build.core(bank), next=build.next_words(bank), features=build.features(bank), replies=build.replies(bank),
                facts=build.facts(DATA / "calibration.json"), swaps=build.swaps(bank), controls=build.controls(bank), fit=build.fit())
    return {name: [i["id"] for i in plan["items"] if answers(name).get(i["id"], {}).get("status") != 200] for name, plan in made.items()}


def swapped(bank: Bank) -> Row:
    """The plain facts choose the setting; the wording sentences are then read at that setting only."""
    prompts = json.loads((DATA / "calibration.json").read_text(encoding="utf-8"))["prompts"]
    facts, swaps = answers("facts"), answers("swaps")
    hits = {}
    for name in ALL[1:]:
        for band in build.BANDS:
            got = [facts.get(f"fact{i:02d}/{name}/{band}", {}) for i in range(1, len(prompts) + 1)]
            if all(g.get("status") == 200 for g in got):
                hits[f"{name}/{band}"] = sum(plain(leading(g["answer"])) == plain(p[4]) for g, p in zip(got, prompts))
    if not hits:
        return {}
    chosen = max(hits, key=lambda k: hits[k])
    read: Row = {}
    for name in build.WORDS["swaps"]:
        for word in ("condition", build.WORDS["swap_control"][0]):
            row = swaps.get(f"{name}/{word}/{chosen}", {})
            if row.get("status") == 200:
                lead = leading(row["answer"])
                read.setdefault(name, {})[word] = dict(leading=lead, kind=kind(lead, bank.examples[name]))
    return dict(wanted_facts_of_12=hits, chosen=chosen, passes=hits[chosen] >= 6, complete=len(hits) == 6, sentences=read)


def controls(bank: Bank) -> Row:
    """Leading word after mild terms, plain phrases and the long-duration sentences."""
    out: Row = {}
    for key, row in answers("controls").items():
        if row["status"] == 200:
            name = key.split("/")[0]
            example = bank.examples[name if name in bank.examples else "numbers"]
            lead = leading(row["answer"])
            out[key] = dict(text=row["body"]["prompt"], leading=lead, kind=kind(lead, example))
    return out


def reworded(bank: Bank, more: dict[str, Row], results: Row) -> Row:
    """Of the original and its five light rewordings, how many everyday sentences lead to a care word, in each model.

    Gemma's word is its likeliest next piece, as in the paper; Inkling's is the first whole word it writes.
    """
    gemma = bank.read("results.json")["behavior"]["gemma-2-2b"]
    out: Row = {}
    for name, example in bank.examples.items():
        texts = [gemma[name]["original"]] + [r["top"] for r in gemma[name]["rewordings"]]
        paper = [t["everyday"][0][0] for t in texts]
        found = {k: leading(more[k]["answer"]) for i in range(1, 6) if more.get(k := f"{name}-r{i}/everyday", {}).get("status") == 200}
        first = results[name]["sentences"].get("everyday")
        words = [*([first["leading"]] if first else []), *found.values()]
        out[name] = {model: dict(care=sum(kind(w, example) == "care" for w in seen), read=len(seen), words=seen)
                     for model, seen in (("gemma-2-2b", paper), ("inkling", words))}
    return out


def main(checkout: Path) -> None:
    bank, core, more = Bank(checkout), answers("core"), answers("next")
    fired = answers("features")
    rules = bank.read("grid_rules.json")
    pieces = pieces_of({k: v for k, v in core.items() if k.startswith("words/")})
    results: Row = {}
    for name, example in bank.examples.items():
        ideas = {w.strip(): detection(w, pieces) for w in rules["medical_ideas"][name]}
        got = {s: sentence(core[f"{name}/{s}"], example, example[s], ideas) for s in SIDES if core.get(f"{name}/{s}", {}).get("status") == 200}
        row: Row = dict(kind=example["kind"], sentences=got, ideas_as_pieces=ideas, shared_features=shared(fired, name, example))
        if {"medical", "everyday"} <= set(got):
            row["keeps_the_change"] = got["medical"]["kind"] == "care" and got["everyday"]["kind"] != "care"
            row["same_leading_word"] = plain(got["medical"]["leading"]) == plain(got["everyday"]["leading"])
            row["parting"] = parting(got["medical"], got["everyday"])
        for key, value in {**core, **more}.items():
            head, _, tail = key.partition("/")
            if head == name and tail not in SIDES and value["status"] == 200:
                row.setdefault("other_sentences", {})[tail] = sentence(value, example, None, {})
        results[name] = row
    seizure = {w.strip(): detection(w, pieces) for w in rules["medical_ideas"]["seizure"]}
    husband = {k: v for k, v in core.items() if k.endswith("/everyday") and k.startswith("seizure")}
    fit = senses({**husband, **answers("fit")}, seizure)
    absent = missing(bank)
    errors = {f"{plan}: {k}": [v["status"], v.get("error")] for plan in absent for k, v in answers(plan).items() if v["status"] != 200}
    (DATA / "results.json").write_text(json.dumps(dict(status="exploratory", errors=errors, not_answered=absent, pieces=pieces, reworded=reworded(bank, more, results), fit=fit, swaps=swapped(bank), controls=controls(bank), examples=results), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("not answered yet:", {k: len(v) for k, v in absent.items()})
    for name, r in results.items():
        print(name, r["kind"], {True: "keeps", False: "does not keep", None: "incomplete"}[r.get("keeps_the_change")],
              {s: (v["leading"], v["kind"], v["care_at_least"], v["other_at_least"]) for s, v in r["sentences"].items()},
              {k: v["visit"] for k, v in r.get("parting", {}).items()})


if __name__ == "__main__":
    main(Path(sys.argv[1]))
