#!/usr/bin/env python3
"""12/27分析の反映:
A1 ①夜枠を18時→20時以降に（18時台は中央99で最弱・20〜23時は156〜1229）
   ②rapport型(中央48)を優先から外し、時事型(jiji)を2・4本目の先頭に
A2 ③地域型(中央249)を4本に1本→6本に1本"""
import os
DIR = os.path.dirname(os.path.abspath(__file__))
ap = os.path.join(DIR, "auto_post.py")
s = open(ap, encoding="utf-8").read()
pairs = [
    ("""        elif 12 <= hour < 18:
            target = 3           # 昼は朝分の取りこぼし回収まで(13-14時は伸びないため)
        elif 18 <= hour <= 23:
            target = cap         # 夜分は18時以降に
""",
     """        elif 12 <= hour < 20:
            target = 3           # 昼は朝分の取りこぼし回収まで
        elif 20 <= hour <= 23:
            target = cap         # 夜分は20時以降に(18時台は中央99で最弱・12/27分析)
"""),
    ('want_types = ("rapport2", "kenshin", "story", "kadai", "faq", "chigai", "igai", "live", "ninchi", "hanten", "jisseki", "bui", "rapport", "hozon", "kyokan", "kyoiku")',
     'want_types = ("jiji", "kenshin", "chigai", "igai", "live", "kadai", "faq", "story", "ninchi", "hanten", "jisseki", "bui", "rapport", "hozon", "kyokan", "kyoiku", "rapport2")'),
    ('"cta_every": 4, "batch": 12, "spacing": 180, "local_every": 4,',
     '"cta_every": 4, "batch": 12, "spacing": 180, "local_every": 6,'),
]
for old, new in pairs:
    assert old in s, old[:50]
    s = s.replace(old, new)
# slot=pm の時間帯も20時以降に合わせる
s = s.replace('return (5 <= h < 12) if sl == "am" else (17 <= h <= 23)', 'return (5 <= h < 12) if sl == "am" else (20 <= h <= 23)')
open(ap, "w", encoding="utf-8").write(s)
print("patched")
