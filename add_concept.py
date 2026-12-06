#!/usr/bin/env python3
"""draft_concept_diet.json（コンセプト由来 kenshin/kadai/story/faq/chigai）をA1バンクへ追加し、
2・4本目の優先型の先頭に入れる。 usage: python3 add_concept.py"""
import json, os, re
DIR = os.path.dirname(os.path.abspath(__file__))
TYPES = {"kenshin", "kadai", "story", "faq", "chigai"}
BAN = re.compile(r"http|lin\.ee|必ず|100%|方へ|人へ|のです|しましょう|すべき|円|限定|続出|下がります|治ります")
dp = os.path.join(DIR, "draft_concept_diet.json")
bp = os.path.join(DIR, "content_bank.json")
draft = json.load(open(dp, encoding="utf-8"))
bank = json.load(open(bp, encoding="utf-8"))
ex = {t["segments"][0].split("\n")[0].strip() for t in bank}
n = skipped = 0
for d in draft:
    segs = [s.strip() for s in d["segments"]]
    hook = segs[0].split("\n")[0].strip()
    if d.get("type") not in TYPES or hook in ex:
        print("除外(型/重複):", hook); skipped += 1; continue
    if any(BAN.search(s) for s in segs) or len(segs[0].replace("\n", "")) > 40:
        print("除外(禁止語/長さ):", hook); skipped += 1; continue
    t = {"type": d["type"], "cat": "concept", "cta": "", "segments": segs}
    if d.get("cta") == "shindan" or "固定投稿" in segs[-1]:
        t["shindan"] = True
    bank.append(t); ex.add(hook); n += 1
json.dump(bank, open(bp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"追加 {n} / 除外 {skipped} / 計 {len(bank)}")

ap = os.path.join(DIR, "auto_post.py")
s = open(ap, encoding="utf-8").read()
old = 'want_types = ("igai", "live", "ninchi", "hanten", "jisseki", "bui", "rapport", "hozon", "kyokan", "kyoiku")'
new = 'want_types = ("kenshin", "story", "kadai", "faq", "chigai", "igai", "live", "ninchi", "hanten", "jisseki", "bui", "rapport", "hozon", "kyokan", "kyoiku")'
if old in s:
    s = s.replace(old, new); open(ap, "w", encoding="utf-8").write(s); print("2・4本目の優先型にコンセプト型を追加")
else:
    print("優先型の行が見つからない（手動確認）")
