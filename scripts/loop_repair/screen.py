"""Exploratory first-word scoring, all-pair denominators, and selection of reply sets."""

from __future__ import annotations

import unicodedata
from collections import Counter, defaultdict
from collections.abc import Iterable

from . import DATA, Row, digest, encode, read
from .collect import preserve
from .bank import PATH, SIDES, code, unpack
from .landed import HOSTED, PLAIN, saved
from .work import runs


def leading(text: str) -> str | None:
    """Keep accents and combining signs. A punctuation mark, even an underscore, is a unit."""
    text = text.lstrip()
    if not text or text.startswith("<|"):
        return None
    if not text[0].isalnum():
        return text[0]
    i = 1
    while i < len(text):
        if (text[i].isalnum() or unicodedata.category(text[i]).startswith("M")
                or (text[i] in "'’-" and i+1 < len(text) and text[i+1].isalnum())):
            i += 1
        else:
            break
    if i == len(text):
        return None  # The observed end might be in the middle of a word.
    return text[:i].casefold()


def membership(word: str | None, lexicon: Row | None, starts: Iterable[str] = ()) -> str | None:
    if not word or not lexicon:
        return None
    for key in ("care", "other"):
        terms = {w.strip().casefold() for w in lexicon[key]}
        if word in terms or any(word.startswith(w) for w in starts if w in terms):
            return key
    return "unlisted"


def readings() -> tuple[dict[str, Row], list[Row]]:
    """Use the earlier full record on exact overlap. Retain the later repetitions for audit."""
    records: dict[str, Row] = {}
    repeats: list[Row] = []
    for name in PLAIN:
        if not (HOSTED / (name + ".json.gz")).exists():
            continue
        data = saved(name)
        for k, row in data["rows"].items():
            current = dict(row, provider="Neuronpedia", source=name + "/" + row["id"])
            if k in records:
                old = records[k]
                repeats.append(dict(key=k, first=old["source"], second=current["source"],
                                    old=leading(old["text"]), new=leading(current["text"]),
                                    same_token=old["output_ids"][0] == current["output_ids"][0]))
            else:
                records[k] = current
    for run, result in runs("screen"):
        for k, row in result.get("rows", {}).items():
            if k in records:
                raise ValueError("Repeated work")
            records[k] = dict(row, provider="NDIF", source=str(run))
    return records, repeats


def score(bank: Row, records: dict[str, Row]) -> dict[str, Row]:
    config = read(DATA / "classification.json")
    out = {}
    for k, p in bank["pairs"].items():
        texts = [bank["prompts"][p[s]] for s in SIDES]
        cue = next((name for name, tails in config["suffixes"].items() if texts[0].endswith(tuple(tails))), "other")
        result = dict(pair=k, family=p["group"], guide=p["guide"], rule=p["rule"], contrast=p["status"],
                      cue=cue, lexicon=p["lexicon"], length=abs(len(texts[0])-len(texts[1])))
        lexicon = bank["lexicons"].get(p["lexicon"])
        for key, text in zip(SIDES, texts, strict=True):
            r = records.get(p[key])
            word = leading(r["text"]) if r else None
            result.update({f"{key}_{n}": v for n, v in dict(
                id=p[key], text=text, word=word, provider=r["provider"] if r else None,
                source=r["source"] if r else None, piece=r["first"] if r else None,
                token=r["output_ids"][0] if r else None, pieces=len(r["input_ids"]) if r else None,
                category=membership(word, lexicon), starts=membership(word, lexicon, config["prefix_sensitivity_only"]),
            ).items()})
        result.update(changed=diff(result, "word"), token_changed=diff(result, "token"),
                      mixed=diff(result, "provider"), lost=loss(result, "category"), lost_starts=loss(result, "starts"))
        out[k] = result
    return out


def diff(p: Row, field: str) -> bool | None:
    x, y = (p[s + "_" + field] for s in SIDES)
    return x != y if x is not None and y is not None else None


def loss(p: Row, field: str) -> bool | None:
    x, y = (p[s + "_" + field] for s in SIDES)
    return x == "care" and y != "care" if x and y else None


def frequency(data: list[Row], key: str) -> Row:
    n = len(data)
    counts = Counter(p[key] for p in data)
    return dict(n=n, changed=counts[True], same=counts[False], missing=counts[None],
                lower=counts[True] / n if n else None, upper=(n - counts[False]) / n if n else None)


def summarize(bank: Row, scores: dict[str, Row]) -> Row:
    panels: dict[str, list[Row]] = defaultdict(list)
    for r in bank["rows"]:
        panels[r["panel"]].append(scores[r["pair"]])
    panels["ranked_distinct"] = list({r["pair"]: r for r in panels["ranked"]}.values())
    panels["union"] = list(scores.values())
    panels["guided"] = [r for r in scores.values() if r["guide"]]
    for label in ("ranked", "ranked_distinct", "union", "guided"):
        for provider in ("NDIF", "Neuronpedia"):
            panels[label + "_" + provider] = [r for r in panels[label] if r["medical_provider"] == provider
                                               and r["everyday_provider"] == provider]
        panels[label + "_mixed"] = [r for r in panels[label] if r["mixed"]]
    return {n: dict(word=frequency(v, "changed"), token=frequency(v, "token_changed"),
                    exact_loss=frequency([p for p in v if p["lexicon"]], "lost"),
                    start_loss=frequency([p for p in v if p["lexicon"]], "lost_starts"))
            for n, v in panels.items()}


def matching(scores: dict[str, Row]) -> tuple[list[Row], list[str]]:
    covered = {k: p for k, p in scores.items() if p["guide"]}
    if any(p["changed"] is None for p in covered.values()):
        raise ValueError("Unresolved eligible readings")
    changed = sorted(k for k, p in covered.items() if p["changed"])
    pool = {k for k, p in covered.items() if not p["changed"]}
    used: set[str] = set()
    matches = []
    for k in changed:
        if not pool:
            matches.append(dict(changed=k, control=None))
            continue
        p = scores[k]

        def order(key: str) -> tuple:
            c = scores[key]
            return (p["family"] != c["family"], p["cue"] != c["cue"], abs(c["length"] - p["length"]), key)

        pick = min(pool - used or pool, key=order)
        matches.append(dict(changed=k, control=pick, reused=pick in used, same_family=not order(pick)[0],
                            same_cue=not order(pick)[1], length_difference=order(pick)[2]))
        used.add(pick)
    covered_groups = {scores[k]["family"] for k in used | set(changed)}
    supplement = []
    for k in sorted(pool - used):
        family = scores[k]["family"]
        if family not in covered_groups:
            supplement.append(k)
            covered_groups.add(family)
    return matches, supplement


def selection(bank: Row, scores: dict[str, Row]) -> Row:
    matches, supplement = matching(scores)
    chosen = {k for m in matches for k in (m["changed"], m["control"]) if k}
    # The named example is a descriptive anchor even if it fails the eligibility test.
    example = next(r["pair"] for r in bank["rows"] if r["id"] == "seizure-england-call")
    if example not in chosen and example not in supplement:
        supplement.append(example)
    chosen.update(supplement)
    questions: dict[str, str] = {}
    pairs: dict[str, list[str]] = {}
    for k in sorted(chosen):
        prompts = bank["pairs"][k]["questions"]
        ids = [code(t) for t in prompts]
        for key, t in zip(ids, prompts, strict=True):
            if questions.setdefault(key, t) != t:
                raise ValueError("Question ID collision")
        pairs[k] = ids
    booked = set(read(DATA / "reserve.json")["planned"]["replies"].values())
    return dict(status="exploratory", inventory=digest(PATH), classification=digest(DATA / "classification.json"),
                matches=matches, supplement=supplement, pairs=pairs, questions=questions,
                reuse=sorted(set(questions) & booked), new=sorted(set(questions) - booked))


if __name__ == "__main__":
    bank = unpack()
    records, duplicates = readings()
    if not set(records) <= set(bank["prompts"]):
        raise ValueError("Unexpected data")
    scores = score(bank, records)
    result = selection(bank, scores)
    print(len(records), "prompts", len(duplicates), "repeated")
    print(len(result["matches"]), "changes", len(result["pairs"]), "pairs")
    print(len(result["reuse"]), "reserved", len(result["new"]), "new questions")
    preserve(DATA / "selection.json", encode(result))
