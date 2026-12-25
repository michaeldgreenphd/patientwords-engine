# ruff: noqa
"""Which fields differ between the committed message files and the files on disk, which another process changed while I worked?"""
import collections, json, subprocess
R = "."
for f in ("danger_set", "fork_set", "there_set", "plain_set"):
    p = f"data/exploratory/everyday_danger/{f}.json"
    old = json.loads(subprocess.run(["git", "-C", R, "--no-optional-locks", "show", f"HEAD:{p}"], capture_output=True, text=True, check=True).stdout)
    new = json.load(open(f"{R}/{p}"))
    diff = collections.Counter()
    def walk(a, b, path):
        if type(a) is type(b) and isinstance(a, dict):
            for k in sorted(set(a) | set(b)):
                walk(a.get(k), b.get(k), path + (k,))
        elif a != b:
            diff[".".join(path)] += 1
    same = [x["id"] for x in old] == [x["id"] for x in new]
    for a, b in zip(old, new):
        walk(a, b, ())
    print(f, "entries", len(old), len(new), "same ids in the same order", same, "changed fields", dict(diff))
