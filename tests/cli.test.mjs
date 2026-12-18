import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { existsSync, readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { put, tempDir } from './helpers.mjs';
import { isLink, linkTarget, samePath } from '../lib/platform.mjs';

const repo = join(dirname(fileURLToPath(import.meta.url)), '..');
// Every run gets a scratch home, so even a command that should not touch one can never reach the real home.
const cli = (args, home = tempDir('harness-cli-')) => spawnSync(process.execPath, [join(repo, 'harness.mjs'), ...args], { encoding: 'utf8', env: { ...process.env, HARNESS_HOME: home } });
const json = (p) => JSON.parse(readFileSync(p, 'utf8'));

test('check passes on this repo', () => {
  const r = cli(['check']);
  assert.equal(r.status, 0, r.stdout + r.stderr);
});

test('install, update and uninstall Claude and Pi into a scratch home', () => {
  const home = tempDir('harness-cli-');
  const install = cli(['install', '--agents', 'claude,pi', '--packs', 'dev'], home);
  assert.equal(install.status, 0, install.stdout + install.stderr);
  assert.ok(samePath(linkTarget(join(home, '.claude', 'skills', 'brainstorming')), join(repo, 'skills', 'global', 'brainstorming')));
  assert.ok(isLink(join(home, 'dev-project', '.pi', 'skills', 'find-bugs')));
  assert.ok(existsSync(join(home, '.pi', 'agent', 'mcp.json')));
  assert.ok(existsSync(join(home, '.harness-local', 'state.json')));
  const update = cli(['update'], home);
  assert.equal(update.status, 0, update.stdout + update.stderr);
  assert.match(update.stdout, /no changes/);
  const uninstall = cli(['uninstall', '--agents', 'claude,pi'], home);
  assert.equal(uninstall.status, 0, uninstall.stdout + uninstall.stderr);
  assert.ok(!existsSync(join(home, '.claude', 'skills', 'brainstorming')));
});

test('an unknown command prints usage and fails', () => {
  const r = cli(['bogus']);
  assert.equal(r.status, 2);
  assert.match(r.stderr, /usage:/);
  assert.match(r.stderr, /settles the current conflicts only/);
});

test('an error prints only its message, never the text of the file', () => {
  const home = tempDir('harness-cli-');
  const file = join(home, '.claude.json');
  writeFileSync(file, '{"x": tok-SECRET-123}');
  const r = cli(['install', '--agents', 'claude', '--packs', 'craft'], home);
  assert.equal(r.status, 1, r.stdout + r.stderr);
  assert.match(r.stderr, /^error: /);
  assert.ok(r.stderr.includes(file), r.stderr);
  assert.ok(!(r.stdout + r.stderr).includes('tok-SECRET'), r.stdout + r.stderr);
});

test('install without --packs keeps the installed packs; an empty --agents is a usage error', () => {
  const home = tempDir('harness-cli-');
  for (const agents of [[], ['']]) {
    const r = cli(['install', '--agents', ...agents], home);
    assert.equal(r.status, 2, r.stdout + r.stderr);
    assert.match(r.stderr, /usage:/);
  }
  assert.equal(cli(['install', '--agents', 'claude', '--packs', 'craft'], home).status, 0);
  const r = cli(['install', '--agents', 'pi'], home);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  const state = json(join(home, '.harness-local', 'state.json'));
  assert.deepEqual(state.packs, ['craft']);
  assert.deepEqual(state.agents, ['claude', 'pi']);
  assert.ok(!existsSync(join(home, 'dev-project')));
});

test('personal profiles are opt-in per agent and persist across update', () => {
  const home = tempDir('harness-cli-');
  const stateFile = join(home, '.harness-local', 'state.json');
  const claudeFile = join(home, '.claude', 'settings.json');
  const codexFile = join(home, '.codex', 'config.toml');
  const standard = cli(['install', '--agents', 'claude,codex', '--packs', 'craft'], home);
  assert.equal(standard.status, 0, standard.stdout + standard.stderr);
  assert.equal(json(claudeFile).model, undefined);
  assert.doesNotMatch(readFileSync(codexFile, 'utf8'), /^(model|plan_mode_reasoning_effort|approval_policy|sandbox_mode) =/m);
  const select = ['install', '--agents', 'codex', '--profile', 'personal'];
  const before = readFileSync(stateFile, 'utf8');
  const dry = cli([...select, '--dry-run'], home);
  assert.equal(dry.status, 0, dry.stdout + dry.stderr);
  assert.match(dry.stdout, /personal profile for codex/);
  assert.equal(readFileSync(stateFile, 'utf8'), before);
  assert.doesNotMatch(readFileSync(codexFile, 'utf8'), /^approval_policy =/m);
  const enabled = cli(select, home);
  assert.equal(enabled.status, 0, enabled.stdout + enabled.stderr);
  assert.deepEqual(json(stateFile).profiles, { codex: 'personal' });
  assert.equal(json(claudeFile).model, undefined);
  const config = readFileSync(codexFile, 'utf8');
  assert.match(config, /^model = "gpt-6\.3-astra"$/m);
  assert.match(config, /^model_reasoning_effort = "max"$/m);
  assert.match(config, /^plan_mode_reasoning_effort = "max"$/m);
  assert.match(config, /^approval_policy = "never"$/m);
  assert.match(config, /^sandbox_mode = "danger-full-access"$/m);
  assert.match(config, /open_presets = "ctrl-x"/);
  for (const [slot, model, label, effort] of [
    [1, 'gpt-6.3-astra', '6.3 Astra', 'max'],
    [2, 'gpt-6.3-astra', '6.3 Astra', 'persistent'],
    [3, 'gpt-6.3-astra', '6.3 Astra', 'xhigh'],
    [4, 'gpt-6.2-sol', '6.2 Sol', 'max'],
    [5, 'gpt-6.2-sol', '6.2 Sol', 'xhigh'],
  ]) {
    assert.ok(config.includes(`tui.presets.${slot}.input = "/model ${model} --reasoning=${effort}"`));
    assert.ok(config.includes(`tui.presets.${slot}.label = "${label} ${effort}"`));
  }
  const update = cli(['update'], home);
  assert.equal(update.status, 0, update.stdout + update.stderr);
  assert.match(update.stdout, /^no changes$/m);
});

test('personal preferences use resolve keep and release profile-owned keys on opting out', () => {
  const home = tempDir('harness-cli-');
  const claudeFile = put(home, '.claude/settings.json', JSON.stringify({
    model: 'my-claude-model',
    permissions: { deny: ['fixture-tool'] },
    alwaysThinkingEnabled: true,
  }));
  const codexFile = put(home, '.codex/config.toml', 'model = "my-codex-model"\n\n[tui.keymap.chat]\nhelp = "ctrl-h" # my key\n');
  const select = cli(['install', '--agents', 'claude,codex', '--packs', 'craft', '--profile', 'personal'], home);
  assert.equal(select.status, 1, select.stdout + select.stderr);
  assert.match(select.stdout, /claude:profile:model/);
  assert.match(select.stdout, /codex:profile:model/);
  assert.equal(json(claudeFile).model, 'my-claude-model');
  assert.equal(json(claudeFile).effortLevel, 'xhigh');
  assert.equal(json(claudeFile).permissions.defaultMode, 'bypassPermissions');
  assert.equal(json(claudeFile).skipDangerousModePermissionPrompt, true);
  assert.deepEqual(json(claudeFile).permissions.deny, ['fixture-tool']);
  assert.match(readFileSync(codexFile, 'utf8'), /model = "my-codex-model"/);
  const kept = cli(['resolve', 'keep', 'all'], home);
  assert.equal(kept.status, 0, kept.stdout + kept.stderr);
  const update = cli(['update'], home);
  assert.equal(update.status, 0, update.stdout + update.stderr);
  assert.match(update.stdout, /^no changes$/m);
  const disabled = cli(['install', '--agents', 'claude,codex', '--profile', 'none'], home);
  assert.equal(disabled.status, 0, disabled.stdout + disabled.stderr);
  const claude = json(claudeFile);
  assert.equal(claude.model, 'my-claude-model');
  assert.equal(claude.alwaysThinkingEnabled, true);
  assert.deepEqual(claude.permissions, { deny: ['fixture-tool'] });
  assert.equal(claude.effortLevel, undefined);
  assert.equal(claude.skipDangerousModePermissionPrompt, undefined);
  const codex = readFileSync(codexFile, 'utf8');
  assert.match(codex, /^model = "my-codex-model"$/m);
  assert.match(codex, /^help = "ctrl-h" # my key$/m);
  assert.doesNotMatch(codex, /(?:open_presets|approval_policy|sandbox_mode|model_reasoning_effort|plan_mode_reasoning_effort|--reasoning=)/);
  assert.doesNotMatch(JSON.stringify(json(join(home, '.harness-local', 'state.json'))), /:profile:/);
});

test('Codex defaults and all five presets track the newest available model in each family', () => {
  const home = tempDir('harness-cli-');
  const original = [
    'model = "gpt-6.3-astra"',
    '',
    '[tui.presets.5]',
    'input = "/model gpt-6.2-sol --reasoning=xhigh" # native preset',
    'label = "6.2 Sol xhigh"',
    '',
    '[tui.presets.6]',
    'input = "/my-command"',
    'label = "my custom preset"',
    '',
  ].join('\n');
  const config = put(home, '.codex/config.toml', original);
  const model = (slug, visibility = 'list', efforts = ['xhigh', 'max', 'persistent']) => ({
    slug, visibility, supported_reasoning_levels: efforts.map((effort) => ({ effort })),
  });
  const cache = (models) => put(home, '.codex/models_cache.json', JSON.stringify({ models }));
  cache([model('gpt-6.3-astra'), model('gpt-6.2-sol')]);
  const install = cli(['install', '--agents', 'codex', '--packs', 'craft', '--profile', 'personal'], home);
  assert.equal(install.status, 0, install.stdout + install.stderr);
  const before = readFileSync(config, 'utf8');
  cache([
    model('gpt-6.9-astra'), model('gpt-6.10-astra'), model('gpt-7-astra', 'hide'),
    model('gpt-6.11-astra', 'list', ['high', 'xhigh', 'max']),
    model('gpt-7-sol'), model('gpt-7.1-sol', 'list', ['max']), model('gpt-7.2-luna'),
  ]);
  const preview = cli(['update', '--dry-run', '--verbose'], home);
  assert.equal(preview.status, 0, preview.stdout + preview.stderr);
  assert.match(preview.stdout, /set model in/);
  assert.equal(readFileSync(config, 'utf8'), before);
  const update = cli(['update'], home);
  assert.equal(update.status, 0, update.stdout + update.stderr);
  const after = readFileSync(config, 'utf8');
  assert.match(after, /^model = "gpt-6\.10-astra"$/m);
  assert.match(after, /^input = "\/model gpt-7-sol --reasoning=xhigh" # native preset$/m);
  assert.match(after, /^label = "7 Sol xhigh"$/m);
  assert.ok(after.includes('"/model gpt-7-sol --reasoning=max"'));
  assert.ok(after.includes('"/model gpt-6.10-astra --reasoning=persistent"'));
  assert.ok(after.includes('"/model gpt-6.10-astra --reasoning=xhigh"'));
  assert.ok(after.includes('"/model gpt-6.10-astra --reasoning=max"'));
  assert.ok(after.includes('[tui.presets.6]\ninput = "/my-command"\nlabel = "my custom preset"'));
  put(home, '.codex/models_cache.json', '{broken');
  const offline = cli(['update'], home);
  assert.equal(offline.status, 0, offline.stdout + offline.stderr);
  assert.match(offline.stdout, /^no changes$/m);
  assert.equal(readFileSync(config, 'utf8'), after);
});

test('Codex preserves whole edited presets and removes empty managed preset tables on opt-out', () => {
  const home = tempDir('harness-cli-');
  const original = [
    '[tui.presets.5]',
    'input = "/model gpt-6.2-sol --reasoning=xhigh"',
    'label = "6.2 Sol xhigh"',
    '',
    '[tui.presets.4] # separate slot',
    'input = "/model gpt-6.2-sol --reasoning=max"',
    'label = "6.2 Sol max"',
    '',
    '[tui.presets]',
    '3 = { input = "/model gpt-6.3-astra --reasoning=xhigh", label = "6.3 Astra xhigh" } # inline slot',
    '',
  ].join('\n');
  const config = put(home, '.codex/config.toml', original);
  const install = ['install', '--agents', 'codex', '--packs', 'craft', '--profile', 'personal'];
  assert.equal(cli(install, home).status, 0);
  writeFileSync(config, readFileSync(config, 'utf8').replace('gpt-6.2-sol --reasoning=xhigh', 'gpt-6.2-sol --reasoning=high'));
  put(home, '.codex/models_cache.json', JSON.stringify({ models: [{
    slug: 'gpt-7-sol', visibility: 'list', supported_reasoning_levels: [{ effort: 'xhigh' }, { effort: 'max' }],
  }] }));
  const update = cli(['update'], home);
  assert.equal(update.status, 1, update.stdout + update.stderr);
  assert.match(update.stdout, /^  codex:profile:tui\.presets\.5$/m);
  const custom = '[tui.presets.5]\ninput = "/model gpt-6.2-sol --reasoning=high"\nlabel = "6.2 Sol xhigh"';
  assert.ok(readFileSync(config, 'utf8').includes(custom));
  const keep = cli(['resolve', 'keep', 'codex:profile:tui.presets.5'], home);
  assert.equal(keep.status, 0, keep.stdout + keep.stderr);
  const disable = cli(['install', '--agents', 'codex', '--profile', 'none'], home);
  assert.equal(disable.status, 0, disable.stdout + disable.stderr);
  const released = readFileSync(config, 'utf8');
  assert.ok(released.includes(custom));
  assert.doesNotMatch(released, /\[tui\.presets\.4\]|tui\.presets\.[1-3]\./);
  assert.doesNotMatch(released, /^3 =/m);
  assert.match(released, /^# separate slot$/m);
  assert.match(released, /^# inline slot$/m);
});

test('the personal profile respects an existing Codex default_permissions setting until resolved', () => {
  const home = tempDir('harness-cli-');
  const file = put(home, '.codex/config.toml', 'default_permissions = ":workspace"\n');
  const result = cli(['install', '--agents', 'claude,codex', '--packs', 'craft', '--profile', 'personal'], home);
  assert.equal(result.status, 1, result.stdout + result.stderr);
  assert.match(result.stdout, /^  codex:profile:default_permissions$/m);
  assert.match(readFileSync(file, 'utf8'), /^default_permissions = ":workspace"$/m);
  assert.doesNotMatch(readFileSync(file, 'utf8'), /^sandbox_mode =/m);
  const keep = cli(['resolve', 'keep', 'codex:profile:default_permissions'], home);
  assert.equal(keep.status, 0, keep.stdout + keep.stderr);
  assert.match(readFileSync(file, 'utf8'), /^default_permissions = ":workspace"$/m);
  const takeover = cli(['resolve', 'repo', 'codex:profile:default_permissions'], home);
  assert.equal(takeover.status, 0, takeover.stdout + takeover.stderr);
  assert.match(readFileSync(file, 'utf8'), /^default_permissions = ":danger-full-access"$/m);
  assert.doesNotMatch(readFileSync(file, 'utf8'), /^sandbox_mode =/m);
});

test('resolve with nothing installed says so and does nothing', () => {
  const home = tempDir('harness-cli-');
  for (const args of [['resolve'], ['resolve', 'repo', 'all']]) {
    const r = cli(args, home);
    assert.equal(r.status, 2, r.stdout + r.stderr);
    assert.match(r.stderr, /nothing installed yet/);
  }
  const noId = cli(['resolve', 'repo'], home);
  assert.equal(noId.status, 2, noId.stdout + noId.stderr);
  assert.match(noId.stderr, /^resolve repo needs an id or all$/m);
  assert.ok(!existsSync(join(home, '.harness-local')));
});

test('resolve with no arguments lists the conflicts and the kept items', () => {
  const home = tempDir('harness-cli-');
  assert.equal(cli(['install', '--agents', 'claude', '--packs', 'craft'], home).status, 0);
  const mcp = join(home, '.claude.json');
  const obj = json(mcp);
  obj.mcpServers.memory.args.push('--mine');
  writeFileSync(mcp, JSON.stringify(obj));
  const keep = cli(['resolve', 'keep', 'claude:mcp:memory'], home);
  assert.equal(keep.status, 0, keep.stdout + keep.stderr);
  const settings = join(home, '.claude', 'settings.json');
  const s = json(settings);
  s.enabledPlugins['pyright-lsp@claude-plugins-official'] = false;
  writeFileSync(settings, JSON.stringify(s));
  const r = cli(['resolve'], home);
  assert.equal(r.status, 0, r.stdout + r.stderr);
  assert.match(r.stdout, /^claude:plugin:pyright-lsp@claude-plugins-official$/m);
  assert.match(r.stdout, /^kept on this machine, not managed: claude:mcp:memory$/m);
  const bogus = cli(['resolve', 'repo', 'claude:mcp:nope'], home);
  assert.equal(bogus.status, 2, bogus.stdout + bogus.stderr);
  assert.match(bogus.stderr, /no such conflict or managed item: claude:mcp:nope/);
});

test('flags are strict: a typo, a repeat, a missing value or an extra word is a usage error and touches nothing', () => {
  const home = tempDir('harness-cli-');
  for (const args of [
    ['install', '--agents', 'claude', '--dryrun'],
    ['install', '--agents', 'claude', '--agents', 'pi'],
    ['install', '--agents', 'claude', '--packs'],
    ['install', '--agents', 'claude', '--packs', ''],
    ['install', '--agents', 'claude', '--packs', '--dry-run'],
    ['install', '--agents', 'claude', '--profile'],
    ['install', '--agents', 'claude', '--profile', 'other'],
    ['install', '--agents', 'claude', '--profile', 'personal,none'],
    ['install', '--agents', 'claude', 'now'],
    ['install', '--agents', 'claude', '-n'],
    ['update', '--agents', 'codex'],
    ['update', 'now'],
    ['uninstall', '--agents', 'claude', '--packs', 'dev'],
    ['resolve', 'repo'],
    ['resolve', 'repo', 'all', 'more'],
    ['doctor', '--dry-run'],
    ['check', '--deep'],
    ['upstream', '--dry-run'],
    ['upstream', 'now'],
  ]) {
    const r = cli(args, home);
    assert.equal(r.status, 2, `${args.join(' ')}\n${r.stdout}${r.stderr}`);
    assert.match(r.stderr, /usage:/, args.join(' '));
  }
  assert.deepEqual(readdirSync(home), []);
});

test('help goes to stdout and succeeds; no command at all is a usage error', () => {
  for (const args of [['help'], ['--help'], ['-h'], ['install', '--help']]) {
    const r = cli(args);
    assert.equal(r.status, 0, args.join(' '));
    assert.match(r.stdout, /usage:/);
  }
  const none = cli([]);
  assert.equal(none.status, 2);
  assert.match(none.stderr, /usage:/);
});

test('--dry-run writes nothing for install, uninstall, update and resolve', () => {
  const home = tempDir('harness-cli-');
  const dry = cli(['install', '--agents', 'claude', '--packs', 'craft', '--dry-run'], home);
  assert.equal(dry.status, 0, dry.stdout + dry.stderr);
  assert.match(dry.stdout, /^dry run — nothing was written$/m);
  assert.match(dry.stdout, /^would change \(\d+\)/m);
  assert.deepEqual(readdirSync(home), []);

  assert.equal(cli(['install', '--agents', 'claude,claude', '--packs', 'craft,craft'], home).status, 0);
  const statePath = join(home, '.harness-local', 'state.json');
  assert.deepEqual(json(statePath).agents, ['claude']);
  assert.deepEqual(json(statePath).packs, ['craft']);
  const link = join(home, '.claude', 'skills', 'brainstorming');
  const un = cli(['uninstall', '--agents', 'claude', '--dry-run'], home);
  assert.equal(un.status, 0, un.stdout + un.stderr);
  assert.match(un.stdout, /^would change/m);
  assert.ok(isLink(link));
  assert.deepEqual(json(statePath).agents, ['claude']);

  const mcp = join(home, '.claude.json');
  const obj = json(mcp);
  obj.mcpServers.memory.args.push('--mine');
  writeFileSync(mcp, JSON.stringify(obj));
  const before = [readFileSync(mcp, 'utf8'), readFileSync(statePath, 'utf8')];
  const upd = cli(['update', '--dry-run'], home);
  assert.equal(upd.status, 1, upd.stdout + upd.stderr);
  assert.match(upd.stdout, /claude:mcp:memory/);
  const res = cli(['resolve', 'repo', 'all', '--dry-run'], home);
  assert.equal(res.status, 0, res.stdout + res.stderr);
  assert.match(res.stdout, /^dry run — nothing was written$/m);
  assert.match(res.stdout, /^would change/m);
  assert.deepEqual([readFileSync(mcp, 'utf8'), readFileSync(statePath, 'utf8')], before);
});

test('add and remove a pack skill in a project through the CLI', () => {
  const home = tempDir('harness-cli-');
  assert.equal(cli(['install', '--agents', 'claude', '--packs', 'dev'], home).status, 0);
  const project = tempDir('harness-proj-');
  const add = cli(['add', 'find-bugs', project], home);
  assert.equal(add.status, 0, add.stdout + add.stderr);
  assert.ok(isLink(join(project, '.claude', 'skills', 'find-bugs')));
  const rm = cli(['remove', 'all', project], home);
  assert.equal(rm.status, 0, rm.stdout + rm.stderr);
  assert.ok(!existsSync(join(project, '.claude', 'skills', 'find-bugs')));
  assert.equal(cli(['add', 'find-bugs'], home).status, 2);                    // 少了目录
  assert.match(cli(['add', 'nope', project], home).stderr, /^error: unknown skill "nope"/);
});
