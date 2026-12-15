#!/usr/bin/env python3
"""draft_kyousaku_yu.json（脊柱管狭窄症）をA2バンクへ type=yt として追加（朝優先枠入り）。"""
import json, os, re
DIR = os.path.dirname(os.path.abspath(__file__))
BAN = re.compile(r"http|lin\.ee|必ず治|100%|方へ|人へ|のです|しましょう|すべき|ではありません|手術は不要")
dp = os.path.join(DIR, "draft_kyousaku_yu.json"); bp = os.path.join(DIR, "content_bank_yu.json")
draft = json.load(open(dp, encoding="utf-8")); bank = json.load(open(bp, encoding="utf-8"))
ex = {t["segments"][0].split("\n")[0].strip() for t in bank}
n = skipped = 0
for d in draft:
    segs = [s.strip() for s in d["segments"]]
    hook = segs[0].split("\n")[0].strip()
    if hook in ex or "脊柱管" not in segs[0] or any(BAN.search(s) for s in segs) or len(segs[0].replace("\n", "")) > 40:
        print("除外:", hook); skipped += 1; continue
    bank.append({"type": "yt", "cat": "kyousaku", "disease": d.get("disease", "腰痛"), "segments": segs}); ex.add(hook); n += 1
json.dump(bank, open(bp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"追加 {n} / 除外 {skipped} / 計 {len(bank)}")
