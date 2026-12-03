# Split environments

Every app (Bliss, Sixth, Statz, Split) is released the same way; Bliss's `docs/ENVIRONMENTS.md` is the model.

| Environment | Branch | Runtime | Database | Public API |
| --- | --- | --- | --- | --- |
| Development | `dev` | FatMan, pm2 `split-server` (3400) | `dev_split_db` | `dev-split-api.dddcreate.com` |
| Staging | `staging` | FatMan, pm2 `split-server-staging` (3500) | `staging_split_db` | `staging-split-api.dddcreate.com` |
| Production | `prod` | Hetzner, pm2 `split-server-production` (3600), `/var/www/apps/production/split` | `split_db` | `split-api.dddcreate.com` |

One process serves the accounts (`/api/auth`, app_kit), the Admin API and the expense API (`services/backend/mysql_app.py`).
The phone app picks its API at build time (`apps/mobile/config/<environment>.json`, `apps/mobile/FLAVORS.md`). No
environment shares secrets or mutable data with another.

## Deploys

`infra/linux/deploy.sh <development|staging|production> <commit>` pulls the environment's checkout to the tested
commit, runs the tests, checks its configuration (`services.identity.deployment_check`: its own database and public
address), migrates its database, checks identity and restarts the API from `infra/pm2` with a clean environment, then
checks `/health` for the deployed commit. Everything it reads is in `secrets/<environment>/split`
(`split.database.env`, `split.identity.env`, the Admin keys) and `secrets/<environment>/dddcreate/smtp.env`.

- Development: the pm2 poller `split-dev-deploy` (`infra/linux/dev-deploy-poll.sh`) runs it for every green dev commit.
- Staging: run by hand on FatMan after the dev -> staging PR is merged, with the staging tip's commit, from a copy of
  `infra/linux` and `infra/paths` (`git archive origin/staging infra/linux infra/paths`), since the deploy pulls the
  checkout it runs in.
- Production: FatMan pushes `prod` to `/var/www/apps/production/split.git` on the Hetzner server; then, there as
  `deploy`, `env -i HOME=$HOME PATH=$PATH TD_ARTIUM_ROOT=/data/artium bash infra/linux/deploy.sh production <commit>`
  after the staging -> prod PR is merged. The database is dumped before a migration.
