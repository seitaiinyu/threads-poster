#!/usr/bin/env python3
"""①want_types を優先順(先頭から順に探す)に。②伸びない投稿を削除。"""
import json, os
DIR = os.path.dirname(os.path.abspath(__file__))
ap = os.path.join(DIR, "auto_post.py")
s = open(ap, encoding="utf-8").read()
old = """    if pick is None and want_types:
        for off in range(n):
            t = bank[(state["idx"] + off) % n]
            if t.get("type") in want_types and dz_ok(t) and hook_of(t) not in seen:
                pick = (state["idx"] + off) % n; break
"""
new = """    if pick is None and want_types:
        # 先頭の型から順に探す（優先順）。同じ型の中では idx から順に回す
        for wt in want_types:
            for off in range(n):
                t = bank[(state["idx"] + off) % n]
                if t.get("type") == wt and dz_ok(t) and hook_of(t) not in seen:
                    pick = (state["idx"] + off) % n; break
            if pick is not None:
                break
"""
assert old in s
s = s.replace(old, new)
open(ap, "w", encoding="utf-8").write(s)
print("優先順に修正")

DROP = {"content_bank.json": ["昨日より朝が1kg重い", "食べてないのに、太る", "オススメのダイエット法を教えて"],
        "content_bank_yu.json": ["「何をやっても腰痛が", "腰痛にストレッチ、", "デスクワークで夕方に"]}
for fn, keys in DROP.items():
    p = os.path.join(DIR, fn)
    bank = json.load(open(p, encoding="utf-8"))
    keep = [t for t in bank if not any(k in t["segments"][0] for k in keys)]
    json.dump(keep, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(fn, "削除", len(bank) - len(keep), "計", len(keep))
