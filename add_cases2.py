#!/usr/bin/env python3
"""draft_cases_diet2.json（フック→画像2投稿目の事例）をA1バンクへ追加。 usage: python3 add_cases2.py"""
import json, os, re
DIR = os.path.dirname(os.path.abspath(__file__))
BAN = re.compile(r"http|lin\.ee|必ず|100%|方へ|人へ|のです|しましょう|すべき")
dp = os.path.join(DIR, "draft_cases_diet2.json")
bp = os.path.join(DIR, "content_bank.json")
draft = json.load(open(dp, encoding="utf-8"))
bank = json.load(open(bp, encoding="utf-8"))
ex = {t["segments"][0].split("\n")[0].strip() for t in bank}
n = skipped = 0
for d in draft:
    segs = [s.strip() for s in d["segments"]]
    hook = segs[0].split("\n")[0].strip()
    img = d.get("image", "")
    if hook in ex or not os.path.exists(os.path.join(DIR, "images", img)):
        print("除外(重複/画像なし):", hook, img); skipped += 1; continue
    if any(BAN.search(s) for s in segs) or re.search(r"[0-9０-９]", segs[0]) or len(segs[0].replace("\n", "")) > 40:
        print("除外(禁止語/数字/長さ):", hook); skipped += 1; continue
    t = {"type": "case2", "cat": "case", "cta": "", "segments": segs, "image": img, "image_at": 1}
    if d.get("cta") == "shindan" or "固定投稿" in segs[-1]:
        t["shindan"] = True
    bank.append(t); ex.add(hook); n += 1
json.dump(bank, open(bp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"追加 {n} / 除外 {skipped} / 計 {len(bank)} / 事例合計 {sum(1 for t in bank if t.get('type') == 'case2')}")
