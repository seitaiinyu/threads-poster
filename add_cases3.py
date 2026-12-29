#!/usr/bin/env python3
"""draft_cases_diet3.json（フック→画像2投稿目の事例）をA1バンクへ追加。 usage: python3 add_cases3.py"""
import json, os, re
DIR = os.path.dirname(os.path.abspath(__file__))
BAN = re.compile(r"http|lin\.ee|必ず|100%|方へ|人へ|のです|しましょう|すべき|ではありません|ほど[^。\n]*ほど|達成者続出|名限定|円")
dp = os.path.join(DIR, "draft_cases_diet3.json")
bp = os.path.join(DIR, "content_bank.json")
draft = json.load(open(dp, encoding="utf-8"))
bank = json.load(open(bp, encoding="utf-8"))
ex = {t["segments"][0].replace("\n", "").strip() for t in bank}
n = skipped = 0
for d in draft:
    segs = [s.strip() for s in d["segments"]]
    lines = segs[0].split("\n")
    hook = segs[0].replace("\n", "")
    img = d.get("image", "")
    if hook in ex or not os.path.exists(os.path.join(DIR, "images", img)):
        print("除外(重複/画像なし):", hook, img); skipped += 1; continue
    bad_hook = len(lines) != 2 or any(len(x) > 18 for x in lines) or re.search(r"[0-9０-９]", segs[0])
    if bad_hook or any(BAN.search(s) for s in segs) or len(segs) != 3:
        print("除外(禁止語/数字/長さ):", hook); skipped += 1; continue
    bank.append({"type": "case2", "cat": "case", "cta": "", "segments": segs, "image": img, "image_at": 1})
    ex.add(hook); n += 1
with open(bp, "w", encoding="utf-8") as f:
    json.dump(bank, f, ensure_ascii=False, indent=1)
print(f"追加 {n} / 除外 {skipped} / 計 {len(bank)} / 事例合計 {sum(1 for t in bank if t.get('type') == 'case2')}")
