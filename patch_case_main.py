#!/usr/bin/env python3
"""A1を「1投稿目=フック / 2投稿目=ビフォーアフター画像」主体に。
- 越谷あるある型(local2)を削除、地域枠を停止(local_every 0)
- 事例(case2)を終日優先、1日5本中3本（1・3・5本目）に"""
import json, os
DIR = os.path.dirname(os.path.abspath(__file__))
bp = os.path.join(DIR, "content_bank.json")
bank = json.load(open(bp, encoding="utf-8"))
before = len(bank)
bank = [t for t in bank if t.get("type") != "local2"]
json.dump(bank, open(bp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"local2を削除: {before - len(bank)}本 / 計 {len(bank)}")

ap = os.path.join(DIR, "auto_post.py")
s = open(ap, encoding="utf-8").read()
old_cfg = '"spacing": 900, "local_every": 4, "dedup_hours": 168, "shindan_weekdays": [1, 4, 6], "image_ab": False'
new_cfg = '"spacing": 900, "local_every": 0, "dedup_hours": 168, "shindan_weekdays": [1, 4, 6], "image_ab": False'
old_types = '''            want_types = ("case2", "ninchi", "hanten", "jisseki", "igai", "bui", "live", "rapport") if 5 <= hour < 12 else None
            # 事例(case2)は1ランに1本まで。3本続けて出すと同じ見た目が並んで表示が落ちる
            if want_types and posted > 0 and state.get("last_type") == "case2":
                want_types = tuple(t for t in want_types if t != "case2")
'''
new_types = '''            # A1: 1・3・5本目は「フック→ビフォーアフター画像」の事例(case2)、2・4本目は文字の型で間を空ける
            if state["count"] % 2 == 0:
                want_types = ("case2", "igai", "live", "ninchi", "hanten")
            else:
                want_types = ("igai", "live", "ninchi", "hanten", "jisseki", "bui", "rapport", "hozon", "kyokan", "kyoiku")
'''
assert old_cfg in s and old_types in s
s = s.replace(old_cfg, new_cfg).replace(old_types, new_types)
open(ap, "w", encoding="utf-8").write(s)
print("auto_post.py 更新OK")
