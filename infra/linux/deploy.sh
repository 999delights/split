#!/usr/bin/env bash
# Split deploy, one environment at a time, the same steps as every app (999delights/bliss infra/linux/deploy.sh).
# On FatMan: development (started by the pm2 poller split-dev-deploy, infra/linux/dev-deploy-poll.sh, for a dev commit
# whose GitHub checks are green) or staging (run by hand after the dev -> staging PR is merged). On the Hetzner server:
# production (run by hand as deploy@ after staging -> prod; the code lives in /var/www/apps/production/split with its
# own .venv). Pull the tested commit, install, test, check the configuration and the database, migrate, then restart
# the API (identity and the expense API in one process) from infra/pm2 and check it.
# Machine folders come from infra/paths (TD_ARTIUM_ROOT or the per-root variables).
#   infra/linux/deploy.sh development|staging|production <40-hex commit>
set -euo pipefail
ENVIRONMENT="${1:-}"
EXPECTED_COMMIT="${2:-}"
usage() { echo "Usage: $0 development|staging|production <40-hex commit>" >&2; exit 2; }
case "$ENVIRONMENT" in
  development) BRANCH=dev; FOLDER=dev; PROCESS=split-server; PORT=3400 ;;
  staging) BRANCH=staging; FOLDER=staging; PROCESS=split-server-staging; PORT=3500 ;;
  production) BRANCH=prod; FOLDER=prod; PROCESS=split-server-production; PORT=3600 ;;
  *) usage ;;
esac
[[ "$EXPECTED_COMMIT" =~ ^[a-f0-9]{40}$ ]] || usage
HERE="$(cd "$(dirname "$0")" && pwd)"
host() { node "$HERE/../paths/hostPaths.cjs" "$@"; }
RUNTIME_ROOT="$(host runtime)"
SECRETS_ROOT="$(host secrets)"
CONFIG_ROOT="$SECRETS_ROOT/$ENVIRONMENT/split"
case "$ENVIRONMENT" in
  development) DEPLOY_ROOT="${SPLIT_DEV_ROOT:-$(host apps split dev)}" ;;
  production) DEPLOY_ROOT="${SPLIT_PROD_ROOT:-/var/www/apps/production/split}" ;;
  *) DEPLOY_ROOT="$(host apps split "$FOLDER")" ;;
esac
if [ "$ENVIRONMENT" = production ]; then DEFAULT_PYTHON="$DEPLOY_ROOT/.venv/bin/python"; else DEFAULT_PYTHON="$RUNTIME_ROOT/venvs/$ENVIRONMENT/split/bin/python"; fi
PYTHON="${SPLIT_PYTHON:-$DEFAULT_PYTHON}"
# Each environment's mail account is shared with DDDCreate; its file holds only SMTP_HOST/PORT/SECURITY/USER/PASSWORD.
SMTP_ENV="${SPLIT_SMTP_ENV_FILE:-$SECRETS_ROOT/$ENVIRONMENT/dddcreate/smtp.env}"
DB_CONFIG="$CONFIG_ROOT/split.database.env"
IDENTITY_CONFIG="$CONFIG_ROOT/split.identity.env"
WITH_ENV="node $HERE/with-env.cjs"
fail() { echo "$*; deployment stopped" >&2; exit 1; }

cd "$DEPLOY_ROOT"
[ "$(git branch --show-current)" = "$BRANCH" ] || fail "Only the $BRANCH checkout is permitted here"
[ -z "$(git status --porcelain)" ] || fail 'Checkout has local changes; refusing pull'
git pull --ff-only origin "$BRANCH"
[ "$(git rev-parse HEAD)" = "$EXPECTED_COMMIT" ] || fail 'Checkout differs from the tested commit'
for file in "$SMTP_ENV" "$DB_CONFIG" "$IDENTITY_CONFIG"; do [ -f "$file" ] || fail "Missing $file"; done

# The venvs are made by uv (no pip inside them); a pip venv works too.
REQUIREMENTS=(-r services/identity/requirements.txt -r infra/db/requirements.txt)
UV="${UV:-$(command -v uv || echo "$HOME/.local/bin/uv")}"
if "$PYTHON" -m pip --version > /dev/null 2>&1; then
  "$PYTHON" -m pip install -q "${REQUIREMENTS[@]}"
else
  "$UV" pip install -q --python "$PYTHON" "${REQUIREMENTS[@]}"
fi
# vendor/app_kit is the pinned app_kit (docs/APP-KIT.md): a changed, missing or extra file stops the deploy
"$PYTHON" infra/scripts/check_vendor.py vendor/app_kit --version 0.3.0
"$PYTHON" -m unittest services.identity.test_runtime services.identity.test_deployment_check services.backend.test_mysql_app tests.test_backend -v

# Only this environment's configuration: never another environment's database or keys.
# The kit checks the mail settings too, so the check gets the environment's SMTP file.
$WITH_ENV "$SMTP_ENV" -- "$PYTHON" -m services.identity.deployment_check --environment "$ENVIRONMENT" --env-file "$IDENTITY_CONFIG" --database-file "$DB_CONFIG"
"$PYTHON" infra/db/db.py db:migrate --env-file "$DB_CONFIG"
"$PYTHON" infra/db/db.py db:validate --env-file "$DB_CONFIG"
$WITH_ENV "$SMTP_ENV" -- "$PYTHON" -m services.identity.runtime --product split --env-file "$IDENTITY_CONFIG" --database-file "$DB_CONFIG" --port "$PORT" --check

# pm2 gets a clean environment: nothing from a runner or an agent session reaches the apps. SMTP comes from its file
# in the secrets folder; the ecosystem passes it to the API.
pm2_clean() {
  env -i HOME="$HOME" PATH="$PATH" LANG=C.UTF-8 TD_ARTIUM_ROOT="${TD_ARTIUM_ROOT:-}" \
    TD_RUNTIME_ROOT="$RUNTIME_ROOT" TD_SECRETS_ROOT="$SECRETS_ROOT" \
    SPLIT_DEPLOYMENT="$ENVIRONMENT" SPLIT_PYTHON="$PYTHON" SPLIT_RELEASE_COMMIT="$EXPECTED_COMMIT" \
    $WITH_ENV "$SMTP_ENV" -- pm2 "$@"
}
# The definition is rebuilt from infra/pm2 on each deploy (startOrRestart keeps an old script path and env).
pm2 delete "$PROCESS" > /dev/null 2>&1 || true
pm2_clean start infra/pm2/ecosystem.config.js --only "$PROCESS"

sleep 5
HEALTH="$(curl -fsS --max-time 10 "http://127.0.0.1:$PORT/health")" || fail 'API health failed'
echo "$HEALTH" | "$PYTHON" -c 'import json,sys; h=json.load(sys.stdin); sys.exit(0 if h.get("status")=="ok" and h.get("mode")=="mysql-identity" and h.get("commit")==sys.argv[1] else 1)' "$EXPECTED_COMMIT" \
  || fail 'API health did not confirm the deployed commit on MySQL identity'

pid="$(pm2 pid "$PROCESS" | tr -d '[:space:]')"
[[ "$pid" =~ ^[0-9]+$ && "$pid" -gt 0 ]] || fail "$PROCESS is not online"
pm2 save
echo "Split $ENVIRONMENT deployed commit $EXPECTED_COMMIT"
