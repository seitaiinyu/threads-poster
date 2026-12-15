#!/usr/bin/env python3
"""指定日以降の自動投稿を、型(type)別に表示数で集計。 usage: ACCOUNT=diet|yu python3 views_by_type.py 2026-12-04"""
import os, sys, json, statistics, urllib.request, urllib.parse
DIR = os.path.dirname(os.path.abspath(__file__))
acct = os.environ.get("ACCOUNT", "diet")
envf = ".env" if acct == "diet" else ".env.yu"
for line in open(os.path.join(DIR, envf), encoding="utf-8"):
    if "=" in line and not line.startswith("#"):
        k, v = line.strip().split("=", 1); os.environ[k] = v.strip().strip('"')
TOK = os.environ["THREADS_ACCESS_TOKEN"]
since = sys.argv[1]
logf = "post_log.jsonl" if acct == "diet" else "post_log_yu.jsonl"
bankf = "content_bank.json" if acct == "diet" else "content_bank_yu.json"
bank = json.load(open(os.path.join(DIR, bankf), encoding="utf-8"))
by = {}
rows = []
for line in open(os.path.join(DIR, logf), encoding="utf-8"):
    r = json.loads(line)
    if r["ts"][:10] < since:
        continue
    pid = r.get("first_id") or r["post_ids"][0]
    q = urllib.parse.urlencode({"metric": "views,likes", "access_token": TOK})
    try:
        d = json.load(urllib.request.urlopen(f"https://graph.threads.net/v1.0/{pid}/insights?{q}"))
        m = {x["name"]: x["values"][0]["value"] for x in d["data"]}
    except Exception:
        continue
    ty = r.get("type") or "?"
    if ty == "case2":
        ty = "case2(画像2段目)" if r.get("image_used") else "case2"
    by.setdefault(ty, []).append(m.get("views", 0))
    rows.append((m.get("views", 0), ty, r["ts"][5:16], r.get("hook", "").split("\n")[0][:30]))
print(f"[{acct}] {since}以降の自動投稿 {len(rows)}本")
for ty, vs in sorted(by.items(), key=lambda x: -statistics.median(x[1])):
    print(f"{ty:18s} {len(vs):3d}本 中央{int(statistics.median(vs)):5d} 平均{int(sum(vs)/len(vs)):5d} 最大{max(vs):6d}")
print("--- 自動投稿TOP6 ---")
for v, ty, ts, h in sorted(rows, reverse=True)[:6]:
    print(f"{v:6d} | {ty} | {ts} | {h}")
print("--- 自動投稿WORST4 ---")
for v, ty, ts, h in sorted(rows)[:4]:
    print(f"{v:6d} | {ty} | {ts} | {h}")
