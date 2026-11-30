# Split identity (app_kit 0.2.1)

The accounts, sessions, Google/Apple sign-in, account emails, account deletion and the Admin contract are
app_kit's, vendored as `vendor/app_kit` (pinned, checksum-verified: `python infra/scripts/check_vendor.py
vendor/app_kit --version 0.2.1`; never edited here: fix the kit, bump its version, re-vendor with its
`tools/vendor.py <this repo> --only python`). Contract and routes: the kit's `docs/README.md` and `docs/HOOKS.md`.

What is Split's own:

| File | What |
|---|---|
| `product.py` | `PRODUCT`: the Split Paper brand and email wording, the six languages, `google_dev_audience='single'`, no notifications, `delete_user_data` (Split's rows of a purged account) and `app_factory` (Split's app) |
| `runtime.py` | `python -m services.identity.runtime [--product split] --env-file ... --database-file ... --port ... [--check]`: the kit's runtime with the mail worker and the hourly account purge |
| `../backend/mysql_app.py` | Split's Flask app: the kit's `/api/auth` and `/api/admin/v1/split` blueprints, the expense API `/api/v1/*`, `/health` |
| `deployment_check.py`, `provision.py` | development configuration check; the kit's provisioning with Split's product |
| `testing.py` | the SQLite test database built from Split's own migrations |
| `test_runtime.py`, `test_mysql.py` | Split's wiring; the upgrade of a live-shaped Split database on MySQL 8 |

Env file keys are unchanged (`split.identity.env.example`). Old Fernet email keys keep working (ring id `k0`).

Run unit tests with `python -m unittest services.identity.test_runtime services.identity.test_deployment_check
services.backend.test_mysql_app`. The database-checks workflow also runs `services.identity.test_mysql` against a
fresh MySQL 8.
