#!/usr/bin/env python3
"""draft_jiji_diet.json（時事・季節フック型, type=jiji）をA1バンクへ追加。"""
import json, os, re
DIR = os.path.dirname(os.path.abspath(__file__))
BAN = re.compile(r"http|lin\.ee|必ず|100%|方へ|人へ|のです|しましょう|すべき|円|限定|続出|下がります|治ります")
dp = os.path.join(DIR, "draft_jiji_diet.json"); bp = os.path.join(DIR, "content_bank.json")
draft = json.load(open(dp, encoding="utf-8")); bank = json.load(open(bp, encoding="utf-8"))
ex = {t["segments"][0].split("\n")[0].strip() for t in bank}
n = skipped = 0
for d in draft:
    segs = [s.strip() for s in d["segments"]]
    hook = segs[0].split("\n")[0].strip()
    if hook in ex or not d.get("until") or any(BAN.search(s) for s in segs) or len(segs[0].replace("\n", "")) > 34:
        print("除外:", hook); skipped += 1; continue
    t = {"type": "jiji", "cat": "jiji", "cta": "", "until": d["until"], "segments": segs}
    if d["until"] == "2027-01-20":
        t["since"] = "2027-01-02"  # 正月太り系は年明けから
    if d.get("cta") == "shindan" or "固定投稿" in segs[-1]:
        t["shindan"] = True
    bank.append(t); ex.add(hook); n += 1
json.dump(bank, open(bp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"追加 {n} / 除外 {skipped} / 計 {len(bank)}")
