"""Configuration check before a deploy changes anything (infra/linux/deploy.sh): the environment's own database and
public address, without connecting to or changing a database."""
import argparse
from dotenv import dotenv_values
from .runtime import load_identity

# each environment: its own database and its own public API (dev-/staging-/split-api.dddcreate.com, docs/ENVIRONMENTS.md)
EXPECTED = {
    'development': ('dev_split_db', 'https://dev-split-api.dddcreate.com/api/auth'),
    'staging': ('staging_split_db', 'https://staging-split-api.dddcreate.com/api/auth'),
    'production': ('split_db', 'https://split-api.dddcreate.com/api/auth'),
}


def check(environment, env_file, database_file):
    if environment not in EXPECTED:
        raise ValueError('Unknown environment')
    database, public_url = EXPECTED[environment]
    values = dotenv_values(env_file)
    if values.get('APP_ENV') != environment or values.get('AUTH_PUBLIC_URL') != public_url:
        raise ValueError('Identity configuration belongs to another environment')
    if dotenv_values(database_file).get('APP_DB_NAME') != database:
        raise ValueError('Database configuration belongs to another environment')
    identity = load_identity(env_file, database_file)
    identity.engine.dispose()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--environment', required=True, choices=sorted(EXPECTED))
    parser.add_argument('--env-file', required=True)
    parser.add_argument('--database-file', required=True)
    args = parser.parse_args()
    try:
        check(args.environment, args.env_file, args.database_file)
    except Exception:
        parser.exit(1, f'Split {args.environment} configuration invalid or incomplete; values suppressed.\n')
    print(f'Split {args.environment} configuration validated; no database changes made.')


if __name__ == '__main__':
    main()
