"""The Split server on app_kit: read the env files, check everything, then serve Split's app on loopback.

    python -m services.identity.runtime [--product split] --env-file ... --database-file ... --port ... [--check]

The kit reads the same env files as before (split.identity.env, split.database.env: AUTH_PUBLIC_URL,
AUTH_SECRET_FILE, AUTH_EMAIL_KEY_FILE, GOOGLE_CLIENT_IDS, APPLE_CLIENT_IDS, MAIL_*, SMTP_*, AUTH_ADMIN_*_TOKEN_FILE;
SMTP host/user/password/port/security from the process environment) and refuses to start on any problem. The app is
services/backend/mysql_app.create_app (product.app_factory). Two workers run in the process: the account-email
outbox (every few seconds) and the account-deletion purge (hourly: accounts past their 7-day grace go, with Split's
own rows, product.delete_user_data). infra/pm2/ecosystem.config.js passes --product split.
"""
import sys
import threading
import time
from dataclasses import replace

from vendor.app_kit import log
from vendor.app_kit.identity import runtime as kit

from .product import PRODUCT

PURGE_EVERY = 3600      # seconds between two purges
PURGE_FIRST = 60        # the first one a minute after start, not in the middle of it


def load_identity(env_file, database_file):
    """The Split Identity from its env file and database file; refuses any configuration problem (ConfigError)."""
    return kit.load_identity(PRODUCT, env_file, database_file)


def purge_once(identity):
    """One purge run; never lets an error stop the worker (each failure is logged without personal data)."""
    try:
        return identity.purge_deleted_accounts()
    except Exception as error:
        log.line(f'[PURGE_FAILED] product={identity.name} step=worker error={type(error).__name__}')
        return 0


def start_purge_worker(identity, every=PURGE_EVERY, first=PURGE_FIRST, sleep=time.sleep):
    def worker():
        sleep(first)
        while True:
            purge_once(identity)
            sleep(every)
    thread = threading.Thread(target=worker, daemon=True, name='split-account-purge')
    thread.start()
    return thread


def app_factory(identity, notifications):
    """Split's app, plus the purge worker (the kit's main starts the mail worker after building the app)."""
    app = PRODUCT.hooks.app_factory(identity, notifications)
    start_purge_worker(identity)
    return app


def without_product(argv):
    """The arguments without --product split (pm2 and the deploy script pass it; the kit knows Split from PRODUCT)."""
    argv = list(argv)
    if '--product' in argv:
        at = argv.index('--product')
        if argv[at + 1:at + 2] != [PRODUCT.name]:
            raise SystemExit('This is the Split identity: --product must be split')
        del argv[at:at + 2]
    return argv


def main(argv=None):
    argv = without_product(sys.argv[1:] if argv is None else argv)
    kit.main(replace(PRODUCT, hooks=replace(PRODUCT.hooks, app_factory=app_factory)), argv)


if __name__ == '__main__':
    main()
