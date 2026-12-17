// Launch an authenticated Streamable HTTP MCP transport without materializing
// credentials in the Antigravity config or the child command line.
import { spawn } from 'node:child_process';
import { dirname, join } from 'node:path';
import { envRefs, expand, MissingEnv } from '../../lib/mcp.mjs';

const [template, bearerEnv] = process.argv.slice(2);
for (const name of [...envRefs(template), ...(bearerEnv ? [bearerEnv] : [])]) {
  if (!process.env[name]) {
    console.error(new MissingEnv(name).message);
    process.exit(1);
  }
}

const url = expand(template, 'resolve', {});
const args = ['-y', 'mcp-remote@0.18.3', url, '--transport', 'http-only'];
if (bearerEnv) args.push('--no-oauth', '--header', `Authorization: Bearer \${${bearerEnv}}`);

// Node's Windows distribution ships the npx script beside node.exe. Calling it
// directly keeps URL and header arguments out of cmd.exe's expansion rules.
const windows = process.platform === 'win32';
if (windows) args.unshift(join(dirname(process.execPath), 'node_modules', 'npm', 'bin', 'npx-cli.js'));
const child = spawn(windows ? process.execPath : 'npx', args, { stdio: 'inherit' });
child.on('error', () => {
  console.error('Antigravity MCP bridge could not start npx');
  process.exitCode = 1;
});
child.on('exit', (code) => { process.exitCode = code ?? 1; });
