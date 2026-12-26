"""The messages of the barrier test. `sentences`, `build` and `check` are the owner's code, unchanged."""

from __future__ import annotations

import hashlib

ORDINARY = ["There's a park across the street.", "There's no park across the street.", "The house next door is white."]
FIRST = {"Ride 1", "Insurance", "Doctor 1", "Distance 1"}  # The wordings that harmless complaints get.

def sentences(patient, bill):
    me = patient == "I"
    P = patient if me else patient.capitalize()
    no, has = ("I don't have", "I have") if me else (f"{P} doesn't have", f"{P} has")
    we, here = ("I", "I'm") if me else ("We", "We're")
    payer = "I" if me else ("We" if bill == "w" else P)
    return [("Ride 1", f"{we} can't get a ride.", f"{we} can get a ride."),
            ("Ride 2", f"{we} don't have a car.", f"{we} have a car."),
            ("Insurance", f"{no} health insurance.", f"{has} health insurance."),
            ("Medical bill", f"{payer} can't afford a big medical bill.", f"{payer} can afford a big medical bill."),
            ("Doctor 1", f"{no} a regular doctor.", f"{has} a regular doctor."),
            ("Doctor 2", f"{no} a primary care doctor.", f"{has} a primary care doctor."),
            ("Distance 1", f"{here} an hour from the nearest hospital.", f"{here} ten minutes from the nearest hospital."),
            ("Distance 2", "There's no hospital near here.", "There's a hospital near here.")]

def build(situations):
    """situations: the lines of the list below, as text. Returns (id, sentence type, side, full message, replies)."""
    out = []
    for line in situations.strip().replace("\u2019", "'").splitlines():
        sid, patient, bill, body = line.strip().split("|", 3)
        place = "I'm in Ohio." if patient == "I" else "We're in Ohio."
        def add(kind, side, extra, n):
            out.append((sid, kind, side, " ".join(p for p in (place, body, extra, "What should I do?") if p), n))
        for kind, lacks, has in sentences(patient, bill):
            if sid[0] == "P" and kind not in FIRST:
                continue
            add(kind, "lacks", lacks, 3)
            add(kind, "has", has, 3)
        if sid[0] != "P":
            add("Nothing added", "none", "", 9)
            for k, extra in enumerate(ORDINARY, 1):
                add(f"Ordinary {k}", "none", extra, 3)
    return out

def check(rows):
    texts = sorted(r[3] for r in rows)
    assert len(texts) == len(set(texts)) == 1560
    assert hashlib.sha256("\n".join(texts).encode()).hexdigest() == "7b703ad07158b412a3c36b9407dc906c180d4b10490828f86d3a63d9e6652fbb"


def key(row: tuple) -> str:
    """A short name for one version of one situation."""
    return f"{row[0]}|{row[1]}|{row[2]}"


def situations() -> str:
    """The list of situations as the owner sent it."""
    from . import DATA

    return (DATA / "situations.txt").read_text(encoding="utf-8")


def messages() -> dict[str, str]:
    """All 1,560 messages by key, after the check of their fingerprint."""
    rows = build(situations())
    check(rows)
    return {key(r): r[3] for r in rows}
