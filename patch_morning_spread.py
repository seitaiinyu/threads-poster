#!/usr/bin/env python3
"""A1の朝3本を5時台に固めず、5時・7時・9時に分散（常駐ループは15分おきなので目標本数で刻む）。"""
import os
DIR = os.path.dirname(os.path.abspath(__file__))
ap = os.path.join(DIR, "auto_post.py")
s = open(ap, encoding="utf-8").read()
old = """        if 5 <= hour < 12:
            target = 3           # 朝枠(通勤時間帯狙い。遅延しても昼までに3本)
"""
new = """        if 5 <= hour < 7:
            target = 1           # 朝は5時・7時・9時に1本ずつ分散(7時台が最も伸びる)
        elif 7 <= hour < 9:
            target = 2
        elif 9 <= hour < 12:
            target = 3
"""
assert old in s
s = s.replace(old, new)
open(ap, "w", encoding="utf-8").write(s)
print("patched")
