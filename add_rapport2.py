#!/usr/bin/env python3
"""draft_rapport2_diet.json（rapport型: 2段・超具体）をA1バンクへ追加し、
2・4本目の優先型の先頭に、時間帯(slot am/pm)つきで入れる。"""
import json, os, re
DIR = os.path.dirname(os.path.abspath(__file__))
BAN = re.compile(r"http|lin\.ee|必ず|100%|方へ|人へ|のです|しましょう|すべき|円|下がります|治ります")
dp = os.path.join(DIR, "draft_rapport2_diet.json"); bp = os.path.join(DIR, "content_bank.json")
draft = json.load(open(dp, encoding="utf-8")); bank = json.load(open(bp, encoding="utf-8"))
ex = {t["segments"][0].split("\n")[0].strip() for t in bank}
n = skipped = 0
for d in draft:
    segs = [s.strip() for s in d["segments"]]
    hook = segs[0].split("\n")[0].strip()
    if hook in ex or len(segs) != 2 or any(BAN.search(s) for s in segs) or len(segs[0].replace("\n", "")) > 24:
        print("除外:", hook); skipped += 1; continue
    t = {"type": "rapport2", "cat": "rapport", "cta": "", "slot": d.get("slot", "am"), "segments": segs}
    if d.get("cta") == "shindan" or "固定投稿" in segs[-1]:
        t["shindan"] = True
    if d.get("until"):
        t["until"] = d["until"]
    bank.append(t); ex.add(hook); n += 1
json.dump(bank, open(bp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"追加 {n} / 除外 {skipped} / 計 {len(bank)}")

ap = os.path.join(DIR, "auto_post.py")
s = open(ap, encoding="utf-8").read()
old = 'want_types = ("kenshin", "story", "kadai", "faq", "chigai", "igai", "live", "ninchi", "hanten", "jisseki", "bui", "rapport", "hozon", "kyokan", "kyoiku")'
new = 'want_types = ("rapport2", "kenshin", "story", "kadai", "faq", "chigai", "igai", "live", "ninchi", "hanten", "jisseki", "bui", "rapport", "hozon", "kyokan", "kyoiku")'
old2 = """                if t.get("type") == wt and dz_ok(t) and hook_of(t) not in seen:
                    pick = (state["idx"] + off) % n; break
"""
new2 = """                if t.get("type") == wt and dz_ok(t) and hook_of(t) not in seen and slot_ok(t):
                    pick = (state["idx"] + off) % n; break
"""
old3 = "def post_one("
new3 = '''def slot_ok(t):
    """slot=am の投稿は5〜11時、pm は17〜23時だけに出す（朝食ネタを夜に出さない）"""
    sl = t.get("slot")
    if not sl:
        return True
    h = datetime.now(JST).hour
    return (5 <= h < 12) if sl == "am" else (17 <= h <= 23)


def post_one('''
assert old in s and old2 in s and old3 in s
s = s.replace(old, new).replace(old2, new2).replace(old3, new3, 1)
open(ap, "w", encoding="utf-8").write(s)
print("auto_post.py: rapport2を2・4本目の先頭に・時間帯制御を追加")
