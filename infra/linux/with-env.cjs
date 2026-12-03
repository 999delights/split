#!/usr/bin/env node
// Run one command with the variables of an env file added (Node's own parser: quotes and special characters stay
// intact; values never pass through a shell or a log). Variables already set win.
//   node infra/linux/with-env.cjs <file.env> -- <command> [args...]
const { spawnSync } = require('node:child_process');
const [file, separator, command, ...args] = process.argv.slice(2);
if (!file || separator !== '--' || !command) {
  console.error('Usage: with-env.cjs <file.env> -- <command> [args...]');
  process.exit(2);
}
process.loadEnvFile(file);
const result = spawnSync(command, args, { stdio: 'inherit', env: process.env });
if (result.error) { console.error(`${command}: ${result.error.message}`); process.exit(1); }
process.exit(result.status ?? 1);
