import { join } from 'node:path';
import { render } from '../mcp.mjs';
import { slash } from '../platform.mjs';

export default {
  title: 'Antigravity Global Instructions',
  enableHint: 'To enable a server for a trusted project, copy its entry into `.agents/mcp_config.json` and set `"disabled": false` there.',
  plan(ctx, servers) {
    const dir = join(ctx.home, '.gemini', 'config');
    const command = `node "${slash(join(ctx.repo, 'scripts', 'hooks', 'guard.mjs'))}"`;
    return {
      skills: {
        global: join(dir, 'skills'),
        pack: (root) => join(root, '.agents', 'skills'),
        copyWorkspace: true,
      },
      prompt: { id: 'antigravity:prompt', file: join(dir, 'AGENTS.md') },
      files: [],
      json: [{
        file: join(dir, 'mcp_config.json'),
        entries: servers.map((s) => ({ id: `antigravity:mcp:${s.name}`, path: ['mcpServers', s.name], value: render.antigravity(s, ctx) })),
      }, {
        file: join(dir, 'hooks.json'),
        entries: [{
          id: 'antigravity:hook:guard',
          path: ['ai-agent-config-sync-guard'],
          value: { PreToolUse: [{ matcher: '^(run_command|read_file|write_file|edit_file)$', hooks: [{ type: 'command', command }] }] },
        }],
      }],
      toml: [],
    };
  },
};
