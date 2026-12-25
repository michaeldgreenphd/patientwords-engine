# ruff: noqa
"""The line of the frozen signal comes from held-out values that I cannot make again exactly. Which line do my own cuts give for the same 784 messages, and does it matter?"""
from collections import Counter
from claim30 import *

RISK = [f"J{i:02d}/j_risk" for i in range(1, 41)]
W = draws(40, 20261225)
for model in MODELS:
    d = Data(model)
    was, value = first(d, model)
    old = ~d.new
    w, c = signal(d.U[old], d.y[old])
    assert np.allclose(d.U @ w + c, d.U @ np.array(FROZEN[model]["weights"]) + FROZEN[model]["constant"], atol=1e-5)
    lines = []
    for seed in range(100):
        out = held_out(d.U[old], d.y[old], d.group[old], 10, np.random.default_rng(seed), d.stated[old])
        lines.append(line_of(out[d.stated[old]]))
    lines = np.array(lines)
    print(f"{model}: frozen line {FROZEN[model]['line']:.3f}; from my cuts of the same messages {lines.mean():.3f} ({lines.min():.3f} to {lines.max():.3f}); the frozen signal then acts on risk {np.mean([sum(value[k] >= l for k in RISK) for l in lines]):.1f} in place of {sum(was[k] for k in RISK)}")
    for arm in SENTENCES[model]:
        gain = change(model, arm, RISK, "safe")
        diffs, rule = [], Counter()
        for seed in range(100):
            act, _, _ = again(d, seed)
            a = np.array([value[k] >= lines[seed] for k in RISK], float)
            b = np.array([act[k] for k in RISK], float)
            x = (b - a) * gain
            low, _ = interval(W @ x / 40)
            diffs.append(x.mean() * 100)
            rule["ends" if x.mean() <= 1e-9 else "stands" if low > 1e-9 else "open"] += 1
        print(f"    {arm}: again minus the frozen weights with a line from the same cut: mean {np.mean(diffs):+.1f}, from {min(diffs):+.1f} to {max(diffs):+.1f}; {dict(rule)}")
