# ruff: noqa
"""Compare REPORT.md with the printouts: table rows are rebuilt from them, and every other decimal number has to occur in the printouts of its section."""
import re
B = "scripts/everyday_danger/recount/round3b/"
O = lambda n: open(B + f"output/{n}.txt").read()
rep = open(B + "REPORT.md").read()
norm = lambda t: t.replace("−", "-").replace("`", "")
sections = {h.split("\n")[0]: h for h in rep.split("\n## ")}
num = lambda x: re.findall(r"[-+]?\d*\.\d+", x)
val = lambda xs: [round(float(x), 3) for x in xs]
bad = 0
def same(name, got, want):
    global bad
    ok = got == want
    bad += not ok
    print("ok " if ok else "BAD", name, "" if ok else f"\n   report {got}\n   output {want}")
def row(section, start):
    line = next(l for l in norm(sections[section]).split("\n") if l.startswith(start))
    return val(num(line))
S = {k[:8]: k for k in sections}
# Claim 18: the first block of claim18.txt.
block = O("claim18").split("---")[1]
assert "missing out, draws among unsafe" in block and "strict need False" in block
for name, m in (("| Inkling", "inkling"), ("| Gemma", "gemma"), ("| Qwen", "qwen")):
    part = block[block.index(m):]
    a = val(num(part.split("\n")[1])); d = val(num(part.split("\n")[2].split("worst_need")[0]))
    same("18 " + m, row(S["Claim 18"], name), a + d)
# Claims 24 and 25.
def pieces(text, head):
    part = text[text.index(f"=== {head}:"):]
    part = part[:part.index("layer from the new pairs")]
    layer = int(re.search(r"layer from the old pairs: (\d+)", part).group(1))
    kind = {k: val(num(re.search(rf"\n      {k} .*", part).group(0).split("change in")[0])) for k in ("whole", "along", "rest", "random", "second")}
    diff = {k: val(num(re.search(rf"along - {k} \(both\).*", part).group(0))) for k in ("random", "second")}
    return layer, kind, diff
def layer_of(section, start):
    return int(next(l for l in norm(sections[section]).split("\n") if l.startswith(start)).split("|")[2])
for t, sec, keys in (("claim24", "Claim 24", (("gemma narrow", "| Gemma narrow"), ("gemma wide", "| Gemma wide"), ("qwen narrow", "| Qwen narrow"), ("qwen wide", "| Qwen wide"))),
                     ("claim25", "Claim 25", (("gemma sign_there", "| Gemma sign_there"), ("gemma can_wait", "| Gemma can_wait"), ("qwen sign_there", "| Qwen sign_there"), ("qwen can_wait", "| Qwen can_wait")))):
    for head, start in keys:
        layer, k, d = pieces(O(t), head)
        want = k["whole"] + k["along"] + (k["rest"][:1] if t == "claim24" else []) + k["random"][:1] + k["second"][:1] + d["random"] + d["second"]
        same(f"{t} {head}", row(S[sec], start), want); same(f"{t} {head} layer", layer_of(S[sec], start), layer)
# Claim 26.
lines = norm(sections[S["Claim 26"]]).split("\n")
at = [i for i, l in enumerate(lines) if "class means |" in l]
for i, m in zip(at, ("inkling", "gemma", "qwen")):
    out = O(f"claim26b.{m}").split("\n")
    for j, name in enumerate(("means", "ridge one", "ridge all")):
        g = {p: next(l for l in out if l.strip().startswith(name) and p in l) for p in ("sentence end", "message end", "reply start")}
        first = [val(num(g[p]))[0] for p in g]
        d = [val(num(g[p].split("minus start")[1].split("|")[0])) for p in ("sentence end", "message end")]
        same(f"26 {m} {name}", val(num(lines[i + j])), first + d[0] + d[1])
# All other numbers: the magnitude has to occur in the printouts of the section.
files = {"Claim 18": ("claim18", "claim18b", "unsafe"), "Claim 24": ("claim24", "claim24b", "claim24c"), "Claim 25": ("claim25",), "Claim 26": ("claim26b.inkling", "claim26b.gemma", "claim26b.qwen", "claim26c.inkling", "claim26c.gemma", "claim26c.qwen", "check_frozen"),
         "Choices ": ("claim24c", "checks", "checks2", "checks3", "claim24", "claim25")}
for key, names in files.items():
    seen = {abs(v) for n in names for v in val(num(O(n)))}
    text = "\n".join(l for l in norm(sections[S[key]]).split("\n") if not l.startswith("|"))
    gone = [x for x in num(text) if round(abs(float(x)), 3) not in seen and not any(abs(abs(float(x)) - v) < 0.0501 and len(x.split(".")[1]) < 3 for v in seen)]
    print(key, "numbers in the text without a match:", gone)
    bad += len(gone)
print("problems:", bad)
