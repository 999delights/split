// FatMan's DEV deploy: every 2 minutes, pull the newest origin/dev commit whose GitHub checks are green and deploy it
// (infra/linux/dev-deploy-poll.sh). Start once from the DEV checkout, with a clean environment:
//   env -i HOME=$HOME PATH=$PATH TD_ARTIUM_ROOT=/data/artium pm2 start infra/pm2/dev-deploy.config.cjs && pm2 save
const path = require('node:path');
const repoRoot = path.resolve(__dirname, '..', '..');
module.exports = {
  apps: [{
    name: 'split-dev-deploy',
    cwd: repoRoot,
    script: path.join(repoRoot, 'infra', 'linux', 'dev-deploy-poll.sh'),
    interpreter: 'bash',
    cron_restart: '*/2 * * * *',
    autorestart: false,
    watch: false,
    env: { TD_ARTIUM_ROOT: process.env.TD_ARTIUM_ROOT || '/data/artium' },
  }],
};
