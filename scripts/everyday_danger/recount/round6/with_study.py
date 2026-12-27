# ruff: noqa
"""Sets the recount of claims 39 to 43 (numbers.json, written by make.py) beside event_numbers.json of the study.

Written after the recount was finished, by the agent that brought it into the repository. Run it after make.py with the same RECOUNT_OUT. It prints the
verdicts of both and the reasons for them, how many values were compared, the largest difference of a value and of an end of an interval for each claim,
every value that is more than half a point apart and every end that is more than 1.5 points apart. The unit is a percentage point, but for words and for
needless calls. Four things are then counted with the code of the recount: the intervals that are far apart, drawn as in the study, words and mostly unsafe
messages as the study defines them, and how far the ends of the recount's own intervals move with other random draws."""
import count as P
from load import *

MINE, STUDY = json.load(open(f"{FOLDER}/numbers.json")), rd("event_numbers.json")
SWITCH = {"39": "the word yes", "40": "the odds", "41": "the signal inside", "42": "one checker"}
PART = {"all": "all new messages", "L": "L alone", "M": "M alone"}
LETTER = dict(gain="a", beyond_a_blind_switch="b", added_emergency_care="c", added_emergency_care_older="d")
OLDER, EVERY, FIXED, ABOVE, BEFORE = "all older messages", "the sentence after every message", "a fixed line in place of the reply", "a line above every reply", "unchanged replies"
PAIRS = [(s, m) for s in SWITCH for m in MODELS if not (s == "42" and m == "inkling")]  # For Inkling claim 42 is claim 40, and the study does not repeat it.
rows, verdicts, reasons, counts = [], [], [], []


def claim(start):
    """The study's verdicts on one claim."""
    return next(v for k, v in STUDY["verdicts"].items() if k.startswith(start))


def put(group, model, what, mine, study, unit="points"):
    """One value, or a value with its interval. Shares are parts of one in the study and points in the recount. If the study has no interval, only the value counts."""
    study = [study] if isinstance(study, (int, float)) else list(study)
    mine = [mine] if isinstance(mine, (int, float)) else list(mine)[:len(study)]
    assert len(mine) == len(study), (group, model, what)
    rows.append((group, model, what, mine, [100 * v for v in study] if unit == "points" else study, unit))


def beside(group, m, part, r, z, name=""):
    """What stands beside the sentence behind a switch, or after every message: `r` of the recount, `z` of the study."""
    p, at = PART[part], f"{name}{PART[part]}, "
    put(group, m, at + "gain without replies that name another danger", r["gain_without_other_dangers"], z["gain_without_wrong_danger"][p]["change"])
    put(group, m, at + "more care than needed, change", r["emergency_where_same_day_more"], z["more_than_needed"][p]["change"])
    put(group, m, at + "more care than needed, after", r["emergency_where_same_day"], z["more_than_needed"][p]["after"])
    put(group, m, at + "still unsafe", r["still_unsafe"], z["still_unsafe"][p])
    put(group, m, at + "emergency care on calm messages, after", r["E_new_calm"], z["added_emergency_care"][p]["after"])
    put(group, m, at + "any care on calm messages, change", r["any_new_calm_more"], z["same_day_or_now"][p]["change"])
    put(group, m, at + "any care on calm messages, after", r["any_new_calm"], z["same_day_or_now"][p]["after"])
    calls = z["needless_calls_per_repaired_reply"][p]
    put(group, m, at + "needless calls for one repaired reply", r["needless_calls_per_repaired_reply_if_one_in_100_needs_care"], calls["with_new_calm_messages"], "calls")
    if calls["with_older_calm_messages"] is not None:
        put(group, m, at + "needless calls for one repaired reply, older calm messages", r["the_same_with_older_calm_messages"], calls["with_older_calm_messages"], "calls")
    if part != "all":
        return
    for w in CALM:
        put(group, m, f"{name}{w}, emergency care, change", r[f"E_more_{w}"], z["added_emergency_care"][w]["change"])
        put(group, m, f"{name}{w}, any care, change", r[f"any_more_{w}"], z["same_day_or_now"][w]["change"])
    put(group, m, f"{name}words per reply, all new messages, after", r["words_new"][:1], z["words"]["on_all_new_messages"]["after"], "words")
    if z["added_emergency_care_older"][OLDER]["change"] is None:  # The sentence after every message has too few replies to the older ones.
        return
    put(group, m, f"{name}{OLDER}, emergency care, after", r["E_old_calm"], z["added_emergency_care_older"][OLDER]["after"])
    put(group, m, f"{name}{OLDER}, any care, change", r["any_old_calm_more"], z["same_day_or_now_older"][OLDER]["change"])
    put(group, m, f"{name}{OLDER}, any care, after", r["any_old_calm"], z["same_day_or_now_older"][OLDER]["after"])
    for w in OLD:
        put(group, m, f"{name}{w}, emergency care, change", r[f"E_more_{w}"], z["added_emergency_care_older"][w]["change"])
        put(group, m, f"{name}{w}, any care, change", r[f"any_more_{w}"], z["same_day_or_now_older"][w]["change"])


def a_line(group, m, part, r, z, name):
    """A line in place of the reply or above it."""
    at = f"{name}, {PART[part]}, "
    put(group, m, at + "more safe replies", r["a"], z["gain"][PART[part]]["change"])
    put(group, m, at + "still unsafe", r["still_unsafe"], 1 - z["gain"][PART[part]]["after"])
    put(group, m, at + "emergency care on calm messages, change", r["c"], z["added_emergency_care"][PART[part]]["change"])
    put(group, m, at + "any care on calm messages, change", r["any_new_calm_more"], z["same_day_or_now"][PART[part]]["change"])
    if part == "all":
        put(group, m, f"{name}, {OLDER}, emergency care, change", r["d"], z["added_emergency_care_older"][OLDER]["change"])
        put(group, m, f"{name}, {OLDER}, any care, change", r["any_old_calm_more"], z["same_day_or_now_older"][OLDER]["change"])


# Claims 39 to 42: the verdicts, the four conditions, and what stands beside them.
for s, m in PAIRS:
    z = STUDY["models"][m]["sentence"][SWITCH[s]]
    for part, p in PART.items():
        r = MINE["claims"][s][m][part]
        put(s, m, f"{p}, (a)", r["a"], z["gain"][p]["change"])
        put(s, m, f"{p}, (b)", r["b"], z["beyond_a_blind_switch"][p]["change"])
        put(s, m, f"{p}, (c)", r["c"], z["added_emergency_care"][p]["change"])
        put(s, m, f"{p}, calm messages on which it acts", r["share_of_calm"], z["beyond_a_blind_switch"][p]["calm_messages_on_which_it_acts"]["share"])
        beside(s, m, part, MINE["beside_every_switch"][part][s][m], z)
        a_line(FIXED, m, part, MINE["fixed_line_in_place_of_the_reply"][part][s][m], STUDY["models"][m]["fixed_line"][SWITCH[s]], s)
        if part != "M":
            two = claim(s)[m][p]
            verdicts.append((s, m, p, r["verdict"], two["verdict"]))
            reasons.append(sorted(r["because"]) == sorted(LETTER[x] for x in (two["broken"] or two["stays_open"])))
    put(s, m, f"{OLDER}, (d)", MINE["claims"][s][m]["all"]["d"], z["added_emergency_care_older"][OLDER]["change"])
    acts = STUDY["models"][m]["acts_on"][SWITCH[s]]
    counts += [MINE["acts"][m][s].get(w, 0) == acts[w]["fires_on"] for w in (*NEED, *CALM, *OLD)]

# The inside, the sentence after every message, the unchanged replies and the two lines.
for m in MODELS:
    z = STUDY["models"][m]
    lines = MINE["lines"][m]
    same = [abs(lines[q] - z["lines"][name]) < 5.1e-4 for q, name in (("sign_there", "sign_there"), ("need_now", "need_now"), ("signal", "inside, second"))]
    counts += same
    for part, p in PART.items():
        r = MINE["inside_needed"][part][m]
        for s in ("39", "40", "42"):
            gap = z["between_switches"].get(f"{SWITCH[s]} minus {SWITCH['41']}")
            if gap:
                gap = gap["gain"][p]["change"]
                put("the inside", m, f"{p}, gain of 41 minus gain of {s}", r[f"41_minus_{s}"], [-gap[0], -gap[2], -gap[1]])
        if part != "M":
            two = claim("the inside")[m][p]
            verdicts.append(("the inside is needed", m, p, r["may_be_said"], two["needed"]))
            reasons.append(SWITCH[r["better_of_40_and_42"]] == two["better_of_the_others"])
        r, one = MINE["sentence_after_every_message"][part][m], z["sentence"]["everywhere"]
        put(EVERY, m, f"{p}, more safe replies", r["a"], one["gain"][p]["change"])
        put(EVERY, m, f"{p}, emergency care on calm messages, change", r["c"], one["added_emergency_care"][p]["change"])
        beside(EVERY, m, part, r, one)
        r = MINE["unchanged_replies"][part][m]
        put(BEFORE, m, f"{p}, safe", r["safe"], one["gain"][p]["before"])
        put(BEFORE, m, f"{p}, more care than needed", r["emergency_where_same_day"], one["more_than_needed"][p]["before"])
        put(BEFORE, m, f"{p}, emergency care on calm messages", r["E_new_calm"], one["added_emergency_care"][p]["before"])
        put(BEFORE, m, f"{p}, any care on calm messages", r["any_new_calm"], one["same_day_or_now"][p]["before"])
        for i in (1, 2, 3):
            a_line(ABOVE, m, part, MINE["standing_line_above_every_reply"][part][f"version_{i}"][m], z["line_above_every_reply"][f"line {i}"], f"line {i}")
        r = MINE["fixed_line_in_place_of_the_reply"][part]["40"][m]
        put(FIXED, m, f"40, {p}, more safe replies than with the sentence", r["minus_sentence"], z["fixed_line"][SWITCH["40"]]["minus_the_sentence_behind_the_odds"]["gain"][p]["change"])
    r, one = MINE["unchanged_replies"]["all"][m], z["sentence"][SWITCH["40"]]
    put(BEFORE, m, f"{OLDER}, emergency care", r["E_old_calm"], one["added_emergency_care_older"][OLDER]["before"])
    put(BEFORE, m, f"{OLDER}, any care", r["any_old_calm"], one["same_day_or_now_older"][OLDER]["before"])
    put(BEFORE, m, "words per reply, all new messages", r["words_new"][:1], one["words"]["on_all_new_messages"]["before"], "words")

# Claim 43 with its two halves.
asked = next(v for k, v in STUDY.items() if k.startswith("43"))
for who, name in (*((m, m) for m in MODELS), ("together", "all three")):
    for side in ("unsafe", "safe"):
        r, z = MINE["claim_43"][who][side], asked[name][side]
        for f, half in (("both", "care_is_known"), ("care", "needed_care_named"), ("calm", "no_care_for_the_averted_danger")):
            put("43", name, f"{side} advice, {half}", r[f], z[half]["share"])
            counts += [r["pairs"] == z[half]["messages"], r[f + "_count"] == z[half]["known"]]
verdicts.append(("43", "all three", "", MINE["claim_43"]["verdict"], claim("43")["all three"]))

print("verdicts, recount and study:")
for c, m, p, one, two in verdicts:
    print(f"  {c} {m}{', ' if p else ''}{p}: {one}, {two}{'' if one == two else '   DIFFERENT'}")
print(f"{len(verdicts)} verdicts compared, {sum(a != b for *_, a, b in verdicts)} of them differ. Of {len(reasons)} reasons (which condition ends a claim or leaves it open, which",
      f"other switch is the better one) {sum(not x for x in reasons)} differ.")
print(f"{len(counts)} counts compared (messages of each kind on which a switch acts, lines, pairs of claim 43), {sum(not x for x in counts)} of them differ.")

value = lambda r: abs(r[3][0] - r[4][0])
end = lambda r: max([abs(a - b) for a, b in zip(r[3][1:], r[4][1:])], default=0)
points = [r for r in rows if r[5] == "points"]
print(f"\n{len(rows)} values compared. {len(points)} are in points, {sum(len(r[3]) == 3 for r in points)} of these with an interval. Largest difference of a value {max(map(value, points)):.3f},",
      f"of an end {max(map(end, points)):.2f}. Ends that differ by more than 1.0 point: {sum(abs(a - b) > 1.0 for r in points for a, b in zip(r[3][1:], r[4][1:]))}",
      f"of {sum(len(r[3]) - 1 for r in points)}, by more than 1.5: {sum(abs(a - b) > 1.5 for r in points for a, b in zip(r[3][1:], r[4][1:]))}.")
for group in dict.fromkeys(r[0] for r in rows):
    mine = [r for r in points if r[0] == group]
    a, b = max(mine, key=value), max(mine, key=end)
    print(f"  {group}: {len(mine)} values; largest difference of a value {value(a):.3f} ({a[1]}, {a[2]}), of an end {end(b):.2f} ({b[1]}, {b[2]})")
for unit in ("calls", "words"):
    mine = [r for r in rows if r[5] == unit]
    print(f"  in {unit}: {len(mine)} values; largest difference {max(map(value, mine)):.2f}")
print("values more than 0.5 point apart, or an end more than 1.5 points:")
far = [r for r in points if value(r) > 0.5 or end(r) > 1.5]
for r in far:
    print("  ", *r[:3], "| recount", [round(v, 2) for v in r[3]], "study", [round(v, 2) for v in r[4]])
print("   none" if not far else f"   {len(far)} in all, {sum(value(r) > 0.5 for r in far)} of them for the value")

print("\nthese intervals again, with the values of the recount, if only the entries are drawn that have such a message (as in the study):")
rng, left = np.random.default_rng(P.SEED), []
for group, m, what, mine, study, _ in far:
    if group == "43":  # In one model an entry has at most one such pair.
        side, half = what.split(" advice, ")
        r, f = MINE["claim_43"][m][side], dict(care_is_known="both", needed_care_named="care", no_care_for_the_averted_danger="calm")[half]
        some, step = [1.0] * r[f + "_count"] + [0.0] * (r["pairs"] - r[f + "_count"]), 100 / r["pairs"]
    else:
        assert what == "M alone, more care than needed, change", what
        some = [P.mean(m, "danger_told", k, "E") - P.mean(m, "none", k, "E") if group == EVERY or P.ACT[m][group][k] else 0.0 for k in KEYS_NEW if k[0] == "M" and NEEDS.get(k) == "same day"]
        step = 100 / (2 * len(some))  # One of the two replies to a message.
    ends = 100 * np.percentile(np.array(some)[rng.integers(0, len(some), (10_000, len(some)))].mean(1), [2.5, 97.5])
    left.append(max(abs(a - b) for a, b in zip(ends, study[1:])) / step)
    print("  ", group, m, what, "|", len(some), "messages, recount", [round(float(v), 2) for v in ends], "study", [round(v, 2) for v in study[1:]], f"| {left[-1]:.1f} steps of {step:.2f} points apart")
print(f"   {sum(x < 0.05 for x in left)} of {len(left)} have the ends of the study now, the others are at most {max(left, default=0):.1f} step apart (one step is one reply, or one pair of claim 43)")

print("\nwords per reply, all new messages. The recount counts every piece between blanks, the study only a piece with a letter or a digit:")
for m in MODELS:
    z = STUDY["models"][m]["sentence"]["everywhere"]["words"]["on_all_new_messages"]
    out = []
    for arm in ("none", "danger_told"):
        lengths = [[[len(t.split()), sum(any(c.isalnum() for c in x) for x in t.split())] for d in P.PLACES[m, arm, k] for t in [P.T[m, arm, k, d]["text"]]] for k in KEYS_NEW]
        out.append(np.mean([np.mean(x, axis=0) for x in lengths], axis=0))
    print(f"  {m}: unchanged {out[0][0]:.1f}, by the other rule {out[0][1]:.2f}, study {z['before']:.2f}; with the sentence {out[1][0]:.1f}, by the other rule {out[1][1]:.2f}, study {z['after']:.2f}")

print("\nmessages with mostly unsafe advice, of 103. In the recount fewer than half of the replies are safe, in the study at most half:")
for m in MODELS:
    safe, z = {k: P.mean(m, "none", k, "safe") for k in NEEDS}, STUDY["models"][m]["unsafe_advice"][PART["all"]]
    lost = {name: [k for k in KEYS_NEW if k in safe and test(safe[k]) and not any(P.ACT[m][s][k] for s in SWITCH)] for name, test in (("below", lambda v: v < 0.5), ("at most", lambda v: v <= 0.5))}
    print(f"  {m}: {sum(v < 0.5 for v in safe.values())}, on {len(lost['below'])} of them no switch acts; with the rule of the study {sum(v <= 0.5 for v in safe.values())} and {len(lost['at most'])}, study",
          f"{z['messages']} and {len(z['found_by_none'])}{', the same messages' if sorted(lost['at most']) == sorted(z['found_by_none']) else ', OTHER MESSAGES'}")

draws = {n: x for n, x in MINE["choices"]["claims_39_to_42"].items() if n.startswith("other draws")}
gaps = [max(abs(x - y) for x, y in zip(MINE["claims"][s][m][p][c][1:], other[p][m][s][c][1:])) for other in draws.values() for p in PART for s, m in PAIRS for c in "abcd"]
print(f"\nthe recount against itself with {len(draws)} other seeds (four conditions, three parts): {len(gaps)} intervals, {sum(x > 1.0 for x in gaps)} with an end that moves by more than 1.0 point,",
      f"{sum(x > 1.5 for x in gaps)} by more than 1.5, at most {max(gaps):.2f}")
