const path = require('node:path');
const { hostPaths } = require(path.join(__dirname, '..', 'paths', 'hostPaths.cjs'));

// One environment per start (infra/linux/deploy.sh <environment>): development and staging on FatMan, production on
// the Hetzner server. Each has its own database, keys and mail settings; nothing is shared.
const deployment = process.env.SPLIT_DEPLOYMENT || 'development';
const settings = {
  development: { name: 'split-server', port: 3400 },
  staging: { name: 'split-server-staging', port: 3500 },
  production: { name: 'split-server-production', port: 3600 },
}[deployment];
if (!settings) throw new Error(`Unknown Split deployment: ${deployment}`);
if (!process.env.SPLIT_PYTHON) throw new Error('Split Python required (SPLIT_PYTHON, set by infra/linux/deploy.sh)');
for (const name of ['SMTP_HOST', 'SMTP_PORT', 'SMTP_SECURITY', 'SMTP_USER', 'SMTP_PASSWORD']) {
  if (!process.env[name]) throw new Error(`Missing required environment variable: ${name}`);
}
// Env files and keys, one folder per environment and app, in the secrets folder (infra/paths: TD_SECRETS_ROOT).
const configDir = hostPaths({ env: process.env }).path('secrets', deployment, 'split');
module.exports = { apps: [{
  name: settings.name,
  script: process.env.SPLIT_PYTHON,
  interpreter: 'none',
  args: ['-m', 'services.identity.runtime', '--product', 'split',
    '--env-file', path.join(configDir, 'split.identity.env'),
    '--database-file', path.join(configDir, 'split.database.env'),
    '--port', String(settings.port)],
  cwd: path.resolve(__dirname, '..', '..'),
  autorestart: true,
  min_uptime: 10000,
  max_restarts: 3,
  watch: false,
  env: {
    APP_ENV: deployment,
    SPLIT_DEPLOYMENT: deployment,
    SPLIT_RELEASE_COMMIT: process.env.SPLIT_RELEASE_COMMIT || '',
    SMTP_HOST: process.env.SMTP_HOST,
    SMTP_PORT: process.env.SMTP_PORT,
    SMTP_SECURITY: process.env.SMTP_SECURITY,
    SMTP_USER: process.env.SMTP_USER,
    SMTP_PASSWORD: process.env.SMTP_PASSWORD,
  },
}] };
