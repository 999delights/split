#!/usr/bin/env bash
# FatMan pulls its own DEV code: every few minutes (pm2 app split-dev-deploy, infra/pm2/dev-deploy.config.cjs) this
# checks origin/dev; a new commit whose GitHub checks all finished green is deployed with deploy.sh development.
# CI stays in its isolated container (td-ci) and never reaches this machine; the machine only reads GitHub.
# Pending checks: try again next time. A failed commit is skipped once and logged; the next green commit deploys.
set -euo pipefail
REPO=999delights/split
HERE="$(cd "$(dirname "$0")" && pwd)"
CHECKOUT="$(cd "$HERE/../.." && pwd)"
STATE_DIR="$(node "$HERE/../paths/hostPaths.cjs" runtime data development split)"
STATE="$STATE_DIR/dev-deploy-skipped"
exec 9> "$STATE_DIR/dev-deploy.lock"
flock -n 9 || { echo "A deploy is already running"; exit 0; }

git -C "$CHECKOUT" fetch -q origin dev
TARGET="$(git -C "$CHECKOUT" rev-parse origin/dev)"
[ "$TARGET" != "$(git -C "$CHECKOUT" rev-parse HEAD)" ] || exit 0
[ "$(cat "$STATE" 2>/dev/null)" != "$TARGET" ] || exit 0

# Every check run of the commit must be finished; success, skipped and neutral count as green.
VERDICT="$(gh api "repos/$REPO/commits/$TARGET/check-runs?per_page=100" --jq '[.check_runs[] | {status, conclusion}]' \
  | node -e 'let s="";process.stdin.on("data",d=>s+=d).on("end",()=>{const r=JSON.parse(s);
      console.log(!r.length?"none":r.some(x=>x.status!=="completed")?"pending"
        :r.every(x=>["success","skipped","neutral"].includes(x.conclusion))?"green":"red")})')"
case "$VERDICT" in
  none) echo "No checks yet for $TARGET"; exit 0 ;;
  pending) echo "Checks still running for $TARGET"; exit 0 ;;
  red) echo "Checks failed for $TARGET: not deployed"; echo "$TARGET" > "$STATE"; exit 0 ;;
esac

echo "Deploying $TARGET"
# The deploy pulls this checkout, which rewrites these scripts: run them from a copy, and replace this shell (exec) so
# nothing more is read from a file that may change. A clean environment: nothing from pm2 (pm_id, which would make pm2
# restart this poller) or from any session.
RUN="$(mktemp -d /tmp/split-dev-deploy.XXXXXX)"
# the scripts of the commit being deployed (not of the old checkout): a change to the deploy itself, like its test
# list, takes effect in the same deploy instead of failing it once and never being retried
git -C "$CHECKOUT" archive "$TARGET" infra/linux infra/paths | tar -x -C "$RUN"
exec env -i HOME="$HOME" PATH="$PATH" LANG=C.UTF-8 TD_ARTIUM_ROOT="${TD_ARTIUM_ROOT:-/data/artium}" SPLIT_DEV_ROOT="$CHECKOUT" \
  bash -c 'bash "$1/infra/linux/deploy.sh" development "$2"; status=$?; rm -rf "$1"; exit $status' _ "$RUN" "$TARGET"
