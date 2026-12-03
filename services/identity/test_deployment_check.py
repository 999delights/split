from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from .deployment_check import EXPECTED, check


def write(folder, environment, url, database):
    env = Path(folder) / 'identity.env'
    env.write_text(f'APP_ENV={environment}\nAUTH_PUBLIC_URL={url}\n')
    db = Path(folder) / 'database.env'
    db.write_text(f'APP_DB_NAME={database}\n')
    return env, db


class DeploymentCheckTests(unittest.TestCase):
    def test_each_environment_validates_its_own_configuration_without_connecting(self):
        for environment, (database, url) in EXPECTED.items():
            with tempfile.TemporaryDirectory() as folder:
                env, db = write(folder, environment, url, database)
                with patch('services.identity.deployment_check.load_identity') as load:
                    check(environment, env, db)
                    load.assert_called_once_with(env, db)
                    load.return_value.engine.connect.assert_not_called()
                    load.return_value.engine.dispose.assert_called_once()

    def test_rejects_another_environments_files_before_loading(self):
        dev_db, dev_url = EXPECTED['development']
        prod_db, prod_url = EXPECTED['production']
        cases = [
            ('production', 'development', dev_url, dev_db),     # DEV files on PROD
            ('staging', 'staging', prod_url, prod_db),          # PROD address and database on STAGING
            ('development', 'development', dev_url, prod_db),   # PROD database on DEV
            ('development', 'development', 'https://split-api.dddcreate.com/api/auth', dev_db),
            ('test', 'test', dev_url, dev_db),
        ]
        for environment, app_env, url, database in cases:
            with tempfile.TemporaryDirectory() as folder:
                env, db = write(folder, app_env, url, database)
                with patch('services.identity.deployment_check.load_identity') as load:
                    with self.assertRaises(ValueError):
                        check(environment, env, db)
                    load.assert_not_called()


if __name__ == '__main__':
    unittest.main()
