#!/bin/bash
# 常駐ループ（両アカウント）。GitHubの定時実行(cron)は大きく間引かれるため、
# 起動したら時間帯に関係なく15分おきに auto_post.py を回し続ける。
# 何時に投稿するかは auto_post.py 側が時間帯ごとの目標本数で決める（深夜は0本）。
# 1ジョブ上限(6h)の手前で自分自身を workflow_dispatch で再起動し、鎖のように常駐させる。
# cron は鎖が切れたときの再起動用。
START=$(date +%s)
while true; do
  H=$(TZ=Asia/Tokyo date +%H); M=$(TZ=Asia/Tokyo date +%M)
  ELAPSED=$(( ($(date +%s) - START) / 60 ))
  if [ $ELAPSED -ge 330 ]; then
    echo "上限が近いので引き継ぎ起動 (JST ${H}:${M})"
    gh workflow run evening_yu.yml || echo "引き継ぎ起動に失敗"
    break
  fi
  echo "=== JST ${H}:${M} ==="
  # 投稿前に最新ログを取り込む（A1はpost_log.jsonlの当日件数が上限判定の基準）
  git pull -q --no-edit --rebase origin main || true
  BATCH=2 python3 auto_post.py || echo "A2は今回失敗、次回に再試行"
  if [ -n "$DIET_USER_ID" ]; then
    echo "--- アカウント1 ---"
    ACCOUNT=diet THREADS_USER_ID="$DIET_USER_ID" THREADS_ACCESS_TOKEN="$DIET_TOKEN" BATCH=1 python3 auto_post.py || echo "A1は今回失敗、次回に再試行"
  fi
  # 途中経過を保存（ジョブが途中で落ちてもログが残るように）
  git pull -q --no-edit --rebase origin main || true
  git add state.json post_log.jsonl state_yu.json post_log_yu.jsonl 2>/dev/null
  git -c user.name=threads-bot -c user.email=bot@users.noreply.github.com commit -qm "auto: 常駐ループ ログ更新 [skip ci]" 2>/dev/null && git push -q origin main 2>/dev/null || true
  sleep 900
done
