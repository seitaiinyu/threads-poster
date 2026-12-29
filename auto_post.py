#!/usr/bin/env python3
"""
ゴールデンタイム自動投稿（両アカウント対応）
- 環境変数 ACCOUNT で対象を切替（"diet"=koshigaya_diet_seitai / "yu"=koshigaya_seitai_yu）
- content_bank_<acct>.json からツリーを巡回で取り出して1ツリー投稿
- 投稿ログを post_log_<acct>.jsonl、進捗を state_<acct>.json に記録
- UID/TOKEN は環境変数 THREADS_USER_ID / THREADS_ACCESS_TOKEN（ワークフローが各アカウントのSecretを渡す）
"""
import os, re, json, time, urllib.request, urllib.parse, sys
from datetime import datetime, timezone, timedelta
from headline_split import fmt_head  # 1投稿目をスマホ向けに改行（投稿時にも適用）

API = "https://graph.threads.net/v1.0"
DIR = os.path.dirname(os.path.abspath(__file__))
JST = timezone(timedelta(hours=9))

# アカウント別設定
# cap: 1日の上限ツリー数 / cta_every: 何投稿に1回CTAを入れるか（1=毎回）
CONFIG = {
    # アカウント1はリーチ制限からの回復のため少量・CTA控えめ
    # batch: 1回の起動で投稿する最大本数（キャッチアップ用） / spacing: 投稿間隔(秒)
    # 回復最優先: 1日4本の少量・質重視運用（正常な投稿頻度でスパム判定を回避）
    # shindan_weekdays: 診断誘導を出す曜日(月=0)。火・金・日の週3本、各日その日の1本目に。
    # 【停止中】2026-07-18〜08-07 は完全停止（シャドウバンのリセット狙い）。
    # from を 2026-08-08 にして自動再開。再開後は1日2本の慎重運用。
    # 現行: 自動はビフォーアフター事例(case2)を1日3本だけ。他の投稿はすべて手動。
    "diet": {"bank": "content_bank.json",    "state": "state.json",    "log": "post_log.jsonl",    "cap": 3,  "from": "2026-08-08", "cta_every": 0, "batch": 1, "spacing": 900, "local_every": 0, "dedup_hours": 168, "shindan_weekdays": [1, 4, 6], "image_ab": False},
    # local_every: N投稿に1本を地域特化(local=True)にする（商圏向け）。地域投稿のCTAは2回に1回
    "yu":   {"bank": "content_bank_yu.json", "state": "state_yu.json", "log": "post_log_yu.jsonl", "cap": 28, "from": "2026-06-11", "cta_every": 4, "batch": 12, "spacing": 180, "local_every": 6, "disease_rotate": True, "shindan_weekdays": [0,1,2,3,4,5,6], "shindan_slots": [0, 14], "dedup_hours": 168},
}

ACCT = os.environ.get("ACCOUNT", "diet")
CFG = CONFIG[ACCT]
UID = os.environ["THREADS_USER_ID"]
TOK = os.environ["THREADS_ACCESS_TOKEN"]


def post(path, params):
    params["access_token"] = TOK
    data = urllib.parse.urlencode(params).encode()
    req = urllib.request.Request(f"{API}/{path}", data=data, method="POST")
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read().decode())


def fetch_recent(hours=48):
    """直近の自分の親投稿から、(フック集合, 当日(JST)の親投稿数) を返す。
    Git状態に依存せず、重複防止と当日上限の両方をAPI実データで担保する。"""
    since = int(time.time()) - hours * 3600
    url = (f"{API}/{UID}/threads?fields=text,timestamp,is_reply&since={since}"
           f"&limit=100&access_token=" + urllib.parse.quote(TOK))
    hooks = set()
    today = business_day()
    today_count = 0
    pages = 0
    while url and pages < 10:
        try:
            d = json.loads(urllib.request.urlopen(url).read().decode())
        except Exception:
            break
        for p in d.get("data", []):
            if p.get("is_reply") or not p.get("text"):
                continue
            hooks.add(p["text"].split("\n")[0].strip())
            ts = datetime.strptime(p["timestamp"], "%Y-%m-%dT%H:%M:%S%z").astimezone(JST)
            if (ts - timedelta(hours=3)).strftime("%Y-%m-%d") == today:
                today_count += 1
        url = d.get("paging", {}).get("next")
        pages += 1
    return hooks, today_count


IMAGE_BASE = "https://raw.githubusercontent.com/seitaiinyu/threads-poster/main/images/"


def publish_tree(segments, image=None, image_at=0):
    """ツリー投稿。image が指定されていれば1投稿目を画像つき(IMAGE)にする。
    画像はリポジトリ(public)の images/ に置いたファイル名で指定する。"""
    prev = None
    ids = []
    for i, text in enumerate(segments):
        if image and i == image_at:
            p = {"media_type": "IMAGE", "image_url": IMAGE_BASE + image, "text": text}
        else:
            p = {"media_type": "TEXT", "text": text}
        if prev:
            p["reply_to_id"] = prev
        cid = post(f"{UID}/threads", p)["id"]
        # 画像は取り込みに数秒かかるため少し長めに待つ。失敗時は1回だけ再試行
        time.sleep(8 if (image and i == image_at) else 2)
        try:
            pid = post(f"{UID}/threads_publish", {"creation_id": cid})["id"]
        except Exception:
            time.sleep(10)
            pid = post(f"{UID}/threads_publish", {"creation_id": cid})["id"]
        ids.append(pid)
        prev = pid
        time.sleep(2)
    return ids


def load(name, default):
    p = os.path.join(DIR, name)
    if os.path.exists(p):
        return json.load(open(p, encoding="utf-8"))
    return default


def save(name, obj):
    json.dump(obj, open(os.path.join(DIR, name), "w"), ensure_ascii=False, indent=1)


def hook_of(tree):
    return tree["segments"][0].split("\n")[0].strip()


# 曜日(月=0〜日=6) → 投稿の型。金=動線。土=共感、日=事例。
CATEGORY_BY_WEEKDAY = {
    0: "empathy", 1: "education", 2: "case", 3: "personality",
    4: "funnel", 5: "empathy", 6: "case",
}


def today_category():
    wd = datetime.now(JST).weekday()
    cat = CATEGORY_BY_WEEKDAY[wd]
    # 回復期のアカウント1は動線(CTA)を出さない → 教育に振替
    if ACCT == "diet" and cat == "funnel" and CFG.get("cta_every", 1) == 0:
        cat = "education"
    return cat


def slot_ok(t):
    """slot=am の投稿は5〜11時、pm は17〜23時だけに出す（朝食ネタを夜に出さない）"""
    sl = t.get("slot")
    if not sl:
        return True
    h = datetime.now(JST).hour
    return (5 <= h < 12) if sl == "am" else (20 <= h <= 23)


def post_one(bank, state, cap, seen, target_cat, want_local=False, want_shindan=False, want_disease=None, want_types=None):
    """1ツリー投稿。診断回>地域回>疾患交互>今日の型 の優先で選ぶ。重複(seen)回避。"""
    n = len(bank)
    pick = None
    def dz_ok(t):
        return want_disease is None or t.get("disease") in (want_disease, "共通")
    # ⓪ 診断回: shindan=True かつ 未投稿 を最優先
    if want_shindan:
        for off in range(n):
            t = bank[(state["idx"] + off) % n]
            if t.get("shindan") and hook_of(t) not in seen:
                pick = (state["idx"] + off) % n; break
    # ⓪.5 朝の勝ちパターン枠: 指定typeかつ疾患一致かつ未投稿
    if pick is None and want_types:
        # 先頭の型から順に探す（優先順）。同じ型の中では idx から順に回す
        for wt in want_types:
            for off in range(n):
                t = bank[(state["idx"] + off) % n]
                if t.get("type") == wt and dz_ok(t) and hook_of(t) not in seen and slot_ok(t):
                    pick = (state["idx"] + off) % n; break
            if pick is not None:
                break
    # diet は want_types(case2) のみ。該当が無ければ他の型に落とさずスキップ
    if pick is None and ACCT == "diet":
        print(f"[{ACCT}] 未投稿の{'/'.join(want_types or ())}が無いためスキップ。")
        return False
    # ① 地域回: local=True かつ 疾患一致 かつ 未投稿
    if pick is None and want_local:
        # 越谷あるある型(local2)を先に、無ければ旧地域型
        for need2 in (True, False):
            for off in range(n):
                t = bank[(state["idx"] + off) % n]
                if t.get("local") and (t.get("type") == "local2") == need2 and dz_ok(t) and hook_of(t) not in seen:
                    pick = (state["idx"] + off) % n; break
            if pick is not None:
                break
    # ② 疾患交互: 指定疾患に厳密一致 かつ 未投稿（共通は含めない＝均等に回すため）
    if pick is None and want_disease is not None:
        for off in range(n):
            t = bank[(state["idx"] + off) % n]
            if t.get("disease") == want_disease and hook_of(t) not in seen:
                pick = (state["idx"] + off) % n; break
    # ③ 今日の型 かつ 未投稿
    if pick is None:
        for off in range(n):
            t = bank[(state["idx"] + off) % n]
            if t.get("cat") == target_cat and hook_of(t) not in seen:
                pick = (state["idx"] + off) % n; break
    # ④ 無ければ 型不問で未投稿
    if pick is None:
        for off in range(n):
            t = bank[(state["idx"] + off) % n]
            if hook_of(t) not in seen:
                pick = (state["idx"] + off) % n; break
    if pick is None:
        print(f"[{ACCT}] 全ツリーが直近投稿済み。スキップ。")
        return False
    state["idx"] = pick
    tree = bank[state["idx"] % len(bank)]
    segs = list(tree["segments"])
    cta_every = CFG.get("cta_every", 1)
    cta_turn = cta_every > 0 and (state["count"] % cta_every == 0)
    if tree.get("shindan"):
        pass  # 診断誘導投稿は③(固定投稿へ誘導)を必ず残す
    elif tree.get("local"):
        # 地域投稿: 最終段がCTA(プロフィール誘導)の場合のみ、2回に1回だけCTAを外す。
        # CTAなしの地域投稿(回復期A1の純価値提供)はそのまま3段で出す。
        last = segs[-1] if segs else ""
        is_cta = "プロフィール" in last
        if is_cta and len(segs) >= 2 and state["count"] % 2 == 1:
            segs = segs[:-1]
    elif "cta" in tree:
        # 3部構成: ③は通常「まとめ」。CTA回は③をCTAに置換（常に3投稿）
        if cta_turn:
            segs = segs[:2] + [tree["cta"]]
    elif re.search(r"「(腰痛|坐骨神経痛)」", segs[-1]) and len(segs) >= 2:
        # LINEプレゼント誘導は常に残す（バンク内で約3割に絞ってあるため過剰にならない）
        pass
    else:
        # 旧形式: CTAは最終段。非CTA回は外す
        if len(segs) >= 2 and (cta_every == 0 or (cta_every > 1 and not cta_turn)):
            segs = segs[:-1]
    # 画像A/Bテスト: 同じ事例文を「画像あり」「文字のみ」で交互に出し、表示数を比べる（image_used に記録）
    image = tree.get("image")
    if image and CFG.get("image_ab"):
        image = image if (state["idx"] % 2 == 0) else None
    segs[0] = fmt_head(segs[0])
    ids = publish_tree(segs, image, int(tree.get("image_at", 0)))
    rec = {"ts": datetime.now(JST).isoformat(), "bank_idx": state["idx"] % len(bank),
           "type": tree.get("type"), "post_ids": ids, "first_id": ids[0],
           "hook": segs[0][:40], "image_used": bool(image)}
    state["last_type"] = tree.get("type")
    with open(os.path.join(DIR, CFG["log"]), "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    seen.add(hook_of(tree))
    state["idx"] += 1
    state["count"] += 1
    save(CFG["state"], state)
    print(f"[{ACCT}] 投稿成功 [{state['count']}/{cap}] type={tree.get('type')} first_id={ids[0]}")
    return True


def business_day():
    """深夜0〜2時は前日の配信枠として扱う（3時始まりの1日）。"""
    return (datetime.now(JST) - timedelta(hours=3)).strftime("%Y-%m-%d")


def logged_count(day):
    """投稿ログ(自動投稿分のみ)から、指定の営業日(JST・3時始まり)の本数を数える。"""
    p = os.path.join(DIR, CFG["log"])
    if not os.path.exists(p):
        return 0
    count = 0
    with open(p, encoding="utf-8") as f:
        for line in f:
            try:
                ts = datetime.fromisoformat(json.loads(line)["ts"]).astimezone(JST)
            except (ValueError, KeyError, TypeError):
                continue  # 空行・壊れた行は数えない
            if (ts - timedelta(hours=3)).strftime("%Y-%m-%d") == day:
                count += 1
    return count


def main():
    today = business_day()
    if today < CFG["from"]:
        print(f"[{ACCT}] 稼働開始日({CFG['from']})前のためスキップ（本日 {today}）")
        return
    bank = load(CFG["bank"], [])
    # 季節限定投稿(until)の期限切れを除外
    bank = [t for t in bank if not t.get("until") or today <= t["until"]]
    # 開始日(since)前の投稿は除外（正月太りネタを年内に出さない等）
    bank = [t for t in bank if not t.get("since") or today >= t["since"]]
    # 曜日限定投稿(wd: 月=0〜日=6)は該当曜日のみ配信対象(例: 週末ネタは金土日だけ)
    wd_now = datetime.now(JST).weekday()
    bank = [t for t in bank if not t.get("wd") or wd_now in t["wd"]]
    if not bank:
        print(f"[{ACCT}] バンクが空です"); return
    state = load(CFG["state"], {"idx": 0, "day": "", "count": 0})
    if state["day"] != today:
        state["day"] = today
        state["count"] = 0
    cap = CFG["cap"]

    # 重複防止＋当日上限: API実データから直近フックと当日投稿数を取得
    seen, today_count = fetch_recent(CFG.get("dedup_hours", 48))
    if ACCT == "diet":
        # diet は手動投稿が多いため、API実数ではなく自動投稿ログの当日件数で数える
        state["count"] = logged_count(today)
    else:
        # 当日数はAPI実数と状態の大きい方を採用（Git状態が失われても過剰投稿しない）
        state["count"] = max(state["count"], today_count)

    # ゴールデンタイム3分割: 現在時刻(JST)に応じて「その枠までの累計目標」まで投稿。
    #   朝枠(〜昼) 1/3 / 夕枠(〜夜21時) 2/3 / 夜枠(22時〜) 全量
    # → 定刻に発火すれば朝・夕・夜へ分散、発火が飛んでも後の枠でキャッチアップ。
    import math
    hour = datetime.now(JST).hour
    # 実データ(14日): 1時914 / 2時843 / 19時856 / 0時610 / 23時572 が好調。
    # 8時48・14時44・20時46 は壊滅的なため、その枠には配信しない。
    # 1日は3時始まり(business_day)なので、深夜0-2時が「その日の最終枠」になる。
    if ACCT == "diet":
        # 自動は1日3本(case2)。値はその時刻までの累計目標。
        # 発火が遅れた分は後の時間帯で追いつく(1回の起動で1本)。
        if 7 <= hour < 12:
            target = 1           # 朝: 1本目(7時以降)
        elif 12 <= hour < 21:
            target = 2           # 昼〜夕: 2本目(12時以降)
        elif 21 <= hour <= 23:
            target = cap         # 夜: 3本目(21時以降)
        else:
            target = 0           # 0〜6時台は投稿しない
        batch = int(os.environ.get("BATCH", CFG.get("batch", 1)))
        spacing = CFG.get("spacing", 240)
        remaining = min(target, cap) - state["count"]
        n = min(batch, remaining)
        if n <= 0:
            print(f"[{ACCT}] 現時点の目標({target})に到達済み（実投稿{state['count']}）。スキップ。")
            return
        return run_batch(bank, state, cap, seen, n, spacing)
    holiday = "2026-09-19" <= today <= "2026-09-23"  # シルバーウィーク(9/24に自動終了)
    if holiday and ACCT == "diet":
        # A1: 5本のまま日中に再配分(朝3→昼までに4→夜5)
        if 5 <= hour < 12:
            target = 3
        elif 12 <= hour < 17:
            target = 4
        elif 17 <= hour <= 23:
            target = cap
        elif hour < 3:
            target = cap
        else:
            target = 0
        return run_batch(bank, state, cap, seen, min(CFG.get("batch",1), min(target,cap)-state["count"]), CFG.get("spacing",240)) if min(target,cap)-state["count"]>0 else print(f"[{ACCT}] 連休配分: 目標到達済み")
    if holiday and ACCT == "yu":
        cap = max(cap, 32)
        if 6 <= hour < 10:
            frac = 0.30
        elif 10 <= hour < 14:
            frac = 0.45
        elif 14 <= hour < 19:
            frac = 0.60
        elif 19 <= hour < 22:
            frac = 0.75
        elif 22 <= hour <= 23:
            frac = 0.88
        elif hour < 3:
            frac = 1.0
        else:
            frac = 0.0
        target = math.ceil(cap * frac)
        batch = int(os.environ.get("BATCH", CFG.get("batch", 1))); spacing = CFG.get("spacing", 240)
        remaining = min(target, cap) - state["count"]
        n = min(batch, remaining)
        if n <= 0:
            print(f"[{ACCT}] 連休配分: 目標({target})到達済み"); return
        return run_batch(bank, state, cap, seen, n, spacing)
    obon = ACCT == "yu" and "2026-08-11" <= today <= "2026-08-17"
    if obon:
        # お盆特別配分: 在宅・帰省で日中もスマホ時間が増えるため、日中枠を開放
        cap = max(cap, 32)
        if 6 <= hour < 10:
            frac = 0.12
        elif 10 <= hour < 14:
            frac = 0.30
        elif 14 <= hour < 19:
            frac = 0.50
        elif 19 <= hour < 22:
            frac = 0.70
        elif 22 <= hour <= 23:
            frac = 0.85
        elif hour < 3:
            frac = 1.0
        else:
            frac = 0.0
    elif 6 <= hour < 10:
        frac = 0.32         # 朝(通勤): 実データで7時中央2091=最強。約9本を配分
    elif 19 <= hour < 22:
        frac = 0.55         # 19-21時は弱め(中央259-392)なので控えめに
    elif 22 <= hour <= 23:
        frac = 0.80
    elif hour < 3:
        frac = 1.0
    else:
        frac = 0.0
    target = math.ceil(cap * frac)
    batch = int(os.environ.get("BATCH", CFG.get("batch", 1)))
    spacing = CFG.get("spacing", 240)  # 投稿間の待機秒
    remaining = min(target, cap) - state["count"]
    n = min(batch, remaining)
    if n <= 0:
        print(f"[{ACCT}] 現時点の目標({target})に到達済み（実投稿{state['count']}）。スキップ。")
        return
    return run_batch(bank, state, cap, seen, n, spacing)


def run_batch(bank, state, cap, seen, n, spacing):
    hour = datetime.now(JST).hour
    today = business_day()
    cat = today_category()
    print(f"[{ACCT}] このランで最大{n}本投稿（本日 {state['count']}/{cap}, 型={cat}, 直近{len(seen)}種回避）")
    local_every = CFG.get("local_every", 0)
    shindan_days = CFG.get("shindan_weekdays", [])
    is_shindan_day = datetime.now(JST).weekday() in shindan_days
    disease_rotate = CFG.get("disease_rotate", False)
    posted = 0
    for i in range(n):
        # diet は case2 のみのため、地域・診断の優先枠は使わない
        want_local = ACCT != "diet" and local_every > 0 and (state["count"] % local_every == 1)
        # 診断誘導: 指定スロット(朝枠の1本目=0, 夜枠の1本目=10)に1本ずつ＝1日2本
        want_shindan = ACCT != "diet" and is_shindan_day and state["count"] in CFG.get("shindan_slots", [0])
        # 疾患交互: 坐骨/腰痛を1本ごとに切替（尽きたら自動で他疾患に補完）
        want_disease = None
        if disease_rotate:
            want_disease = "腰痛" if state["count"] % 2 == 0 else "坐骨"
        # 朝枠は実データで伸びている型(意外な部位/不安名指し/9割断定)に限定
        if ACCT == "diet":
            # A1: 自動はビフォーアフター事例(case2・画像は2投稿目)だけ
            want_types = ("case2",)
        else:
            want_types = ("ninchi", "hanten", "yt", "bui", "dantei", "winning") if 6 <= hour < 10 else None
        try:
            ok = post_one(bank, state, cap, seen, cat, want_local, want_shindan, want_disease, want_types)
            if not ok:
                break
            posted += 1
        except Exception as e:
            print(f"[{ACCT}] 投稿失敗: {e}", file=sys.stderr)
            sys.exit(1)
        if i < n - 1:
            time.sleep(spacing)


if __name__ == "__main__":
    main()
