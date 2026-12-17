import test, { beforeEach } from 'node:test';
import assert from 'node:assert/strict';
import { cpSync, existsSync, readFileSync, mkdirSync, writeFileSync, renameSync, rmSync, chmodSync, realpathSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { join } from 'node:path';
import { fixtureRepo, tempDir, put } from './helpers.mjs';
import { makeContext, isLink, linkTarget, samePath, makeDirLink, removeLink } from '../lib/platform.mjs';
import { addSkills, removeSkills, projectKey, excludeText } from '../lib/projects.mjs';
import { runInstall } from '../lib/engine.mjs';
import { doctor } from '../lib/doctor.mjs';

const git = (...args) => spawnSync('git', args, { encoding: 'utf8' });
let repo, home, project, ctx;
const state = () => JSON.parse(readFileSync(join(repo, '.local/state.json'), 'utf8'));
const L = (agent, name) => join(project, agent === 'claude' ? '.claude' : '.pi', 'skills', name);

beforeEach(() => {
  repo = fixtureRepo();
  home = tempDir('harness-home-');
  project = tempDir('harness-project-');
  ctx = makeContext({ repo, home });
  mkdirSync(join(repo, '.local'), { recursive: true });
  writeFileSync(join(repo, '.local/state.json'), JSON.stringify({ version: 1, agents: ['claude', 'pi'], packs: ['dev'], entries: {} }));
});

test('add links a pack skill into every installed agent and records it', () => {
  addSkills(ctx, { project, names: ['gamma', 'delta'] });
  assert.ok(samePath(linkTarget(L('claude', 'gamma')), join(repo, 'skills/project-packs/dev-project/skills/gamma')));
  assert.ok(samePath(linkTarget(L('pi', 'delta')), join(repo, 'skills/project-packs/dev-project/frontend/skills/delta')));
  assert.deepEqual(state().projects[projectKey(state(), project)], ['delta', 'gamma']);
  assert.deepEqual(addSkills(ctx, { project, names: ['gamma'] }).changes, []);
});

test('Antigravity adds and removes a workspace copy through the project commands', () => {
  git('init', '-q', project);
  runInstall(ctx, { agents: ['antigravity'], packs: ['dev'] });
  const copy = join(project, '.agents', 'skills', 'gamma');
  assert.deepEqual(addSkills(ctx, { project, names: ['gamma'] }).conflicts, []);
  assert.ok(existsSync(join(copy, 'SKILL.md')) && !isLink(copy));
  assert.equal(git('-C', project, 'status', '--porcelain', '--untracked-files=all').stdout, '');
  assert.deepEqual(addSkills(ctx, { project, names: ['gamma'] }).changes, []);
  assert.deepEqual(removeSkills(ctx, { project, names: 'all' }).conflicts, []);
  assert.equal(existsSync(copy), false);
});

test('Antigravity keeps an existing identical user copy until a conflict is resolved', () => {
  runInstall(ctx, { agents: ['antigravity'], packs: ['dev'] });
  const source = join(repo, 'skills', 'project-packs', 'dev-project', 'skills', 'gamma', 'SKILL.md');
  const personal = put(project, '.agents/skills/gamma/SKILL.md', readFileSync(source));
  assert.ok(addSkills(ctx, { project, names: ['gamma'] }).conflicts.some((c) => c.msg.includes('gamma')));
  removeSkills(ctx, { project, names: 'all' });
  assert.ok(existsSync(personal));
});

test('Antigravity treats a copy brought over by the user as personal content', () => {
  runInstall(ctx, { agents: ['antigravity'], packs: ['dev'] });
  const original = join(home, 'dev-project', '.agents', 'skills', 'gamma');
  const personal = join(project, '.agents', 'skills', 'gamma');
  cpSync(original, personal, { recursive: true });
  assert.ok(addSkills(ctx, { project, names: ['gamma'] }).conflicts.some((c) => c.msg.includes('gamma')));
  removeSkills(ctx, { project, names: 'all' });
  assert.ok(existsSync(join(personal, 'SKILL.md')));
});

test('a real path to a pack reached through a home alias cannot be re-owned by add', () => {
  const homeAlias = join(tempDir('harness-home-alias-'), 'home');
  makeDirLink(home, homeAlias);
  const aliasCtx = makeContext({ repo, home: homeAlias });
  runInstall(aliasCtx, { agents: ['antigravity'], packs: ['dev'] });
  const pack = join(realpathSync(home), 'dev-project');
  assert.throws(() => addSkills(aliasCtx, { project: pack, names: ['gamma'] }), /not a project folder/);
  assert.ok(existsSync(join(pack, '.agents', 'skills', 'gamma', 'SKILL.md')));
});

test('Antigravity leaves an edited workspace copy visible in Git on remove', () => {
  git('init', '-q', project);
  runInstall(ctx, { agents: ['antigravity'], packs: ['dev'] });
  addSkills(ctx, { project, names: ['gamma'] });
  const edited = put(project, '.agents/skills/gamma/SKILL.md', 'local edit\n');
  removeSkills(ctx, { project, names: 'all' });
  assert.equal(readFileSync(edited, 'utf8'), 'local edit\n');
  assert.match(git('-C', project, 'status', '--porcelain', '--untracked-files=all').stdout, /\.agents\/skills\/gamma\/SKILL\.md/);
});

test('Antigravity skips a project skill folder that resolves outside the workspace', () => {
  runInstall(ctx, { agents: ['antigravity'], packs: ['dev'] });
  const outside = tempDir('harness-outside-project-');
  makeDirLink(outside, join(project, '.agents', 'skills'));
  const report = addSkills(ctx, { project, names: ['gamma'] });
  assert.ok(report.warnings.some((warning) => /outside (?:its|the) workspace/.test(warning)));
  assert.equal(existsSync(join(outside, 'gamma')), false);
});

test('uninstalling another agent leaves an Antigravity project conflict available to resolve', () => {
  runInstall(ctx, { agents: ['antigravity'], packs: ['dev'] });
  addSkills(ctx, { project, names: ['gamma'] });
  const edited = put(project, '.agents/skills/gamma/SKILL.md', 'local edit\n');
  runInstall(ctx, { agents: ['claude'], packs: ['dev'], uninstall: true });
  const report = runInstall(ctx, { agents: ['antigravity'], packs: ['dev'], dryRun: true });
  assert.ok(report.conflicts.some((conflict) => conflict.msg.includes('.agents')));
  assert.equal(readFileSync(edited, 'utf8'), 'local edit\n');
});

test('a pinned missing Antigravity copy leaves Git exclusions idempotent', () => {
  git('init', '-q', project);
  runInstall(ctx, { agents: ['antigravity'], packs: ['dev'] });
  addSkills(ctx, { project, names: ['gamma'] });
  const copy = join(project, '.agents', 'skills', 'gamma');
  rmSync(copy, { recursive: true });
  const id = `antigravity:skill:${join(projectKey(state(), project), '.agents', 'skills', 'gamma')}`;
  runInstall(ctx, { agents: ['antigravity'], packs: ['dev'], resolutions: { [id]: 'keep' } });
  assert.deepEqual(runInstall(ctx, { agents: ['antigravity'], packs: ['dev'], dryRun: true }).changes, []);
  assert.deepEqual(runInstall(ctx, { agents: ['antigravity'], packs: ['dev'] }).changes, []);
});

test('add refuses an unknown name, a global skill and a missing folder, and writes nothing', () => {
  assert.throws(() => addSkills(ctx, { project, names: ['gamma', 'nope'] }), /unknown skill "nope"/);
  assert.throws(() => addSkills(ctx, { project, names: ['alpha'] }), /"alpha" is a global skill/);
  assert.throws(() => addSkills(ctx, { project: join(project, 'missing'), names: ['gamma'] }), /no such folder/);
  assert.ok(!existsSync(join(project, '.claude')));
  assert.deepEqual(state().projects ?? {}, {});
});

test('add refuses a file given as the project', () => {
  const file = put(tempDir('harness-file-'), 'notes.txt', 'x\n');
  assert.throws(() => addSkills(ctx, { project: file, names: ['gamma'] }), /no such folder/);
  assert.deepEqual(state().projects ?? {}, {});
});

test('a new name leaves a link made by hand into another repo skill as it is', () => {
  const other = join(repo, 'skills/project-packs/dev-project/frontend/skills/delta');
  makeDirLink(other, L('claude', 'gamma'));
  const r = addSkills(ctx, { project, names: ['gamma'] });
  assert.ok(samePath(linkTarget(L('claude', 'gamma')), other));
  assert.ok(r.warnings.some((w) => /left as it is/.test(w) && w.includes(L('claude', 'gamma'))), r.warnings.join('\n'));
  assert.ok(!r.changes.some((c) => c.startsWith('relink ')));
  assert.ok(isLink(L('pi', 'gamma')));
});

test('a place that cannot be linked is a warning; what was linked is recorded, excluded and removable', () => {
  git('init', '-q', project);
  put(project, '.pi', 'a file, not a folder\n');
  const r = addSkills(ctx, { project, names: ['gamma'] });
  assert.ok(r.warnings.some((w) => w.includes(L('pi', 'gamma'))), r.warnings.join('\n'));
  assert.ok(isLink(L('claude', 'gamma')));
  assert.deepEqual(Object.values(state().projects), [['gamma']]);
  const ex = readFileSync(join(project, '.git/info/exclude'), 'utf8');
  assert.ok(ex.includes('/.claude/skills/gamma\n') && !ex.includes('/.pi/'), ex);
  assert.equal(git('-C', project, 'status', '--porcelain', '--untracked-files=all').stdout, '?? .pi\n');
  removeSkills(ctx, { project, names: 'all' });
  assert.ok(!existsSync(L('claude', 'gamma')));
});

test('an exclude file that cannot be written means no new link, and earlier ones stay recorded', { skip: process.getuid?.() === 0 }, () => {
  git('init', '-q', project);
  addSkills(ctx, { project, names: ['delta'] });
  const file = join(project, '.git/info/exclude');
  chmodSync(file, 0o444);
  try {
    const r = addSkills(ctx, { project, names: ['gamma'] });
    assert.ok(r.warnings.some((w) => w.includes(file)), r.warnings.join('\n'));
    assert.ok(!existsSync(L('claude', 'gamma')) && !existsSync(L('pi', 'gamma')));
    assert.ok(isLink(L('claude', 'delta')) && isLink(L('pi', 'delta')));
    assert.equal(git('-C', project, 'status', '--porcelain', '--untracked-files=all').stdout, '');
    assert.deepEqual(Object.values(state().projects), [['delta']]);
  } finally {
    chmodSync(file, 0o644);
  }
});

test('git that cannot be run is a warning naming the project', () => {
  const saved = process.env.PATH;
  process.env.PATH = '';
  try {
    const r = addSkills(ctx, { project, names: ['gamma'] });
    assert.ok(r.warnings.some((w) => w.startsWith('git not found') && w.includes(project)), r.warnings.join('\n'));
  } finally {
    process.env.PATH = saved;
  }
});

test('one project reached by its real path and through a folder link is one entry, excluded as one', () => {
  const top = tempDir('top-');
  git('init', '-q', top);
  const real = join(top, 'proj');
  mkdirSync(real);
  const via = join(tempDir('via-'), 'proj');
  makeDirLink(real, via);
  addSkills(ctx, { project: real, names: ['gamma'] });
  addSkills(ctx, { project: via, names: ['delta'] });
  assert.deepEqual(Object.values(state().projects), [['delta', 'gamma']]);
  const ex = readFileSync(join(top, '.git/info/exclude'), 'utf8');
  for (const l of ['/proj/.claude/skills/gamma\n', '/proj/.pi/skills/gamma\n', '/proj/.claude/skills/delta\n', '/proj/.pi/skills/delta\n']) assert.ok(ex.includes(l), l);
  assert.equal(git('-C', top, 'status', '--porcelain', '--untracked-files=all').stdout, '');
});

test('a real folder or a foreign link with the same name is left alone and reported', () => {
  // Even a copy identical to the repo's is not replaced.
  put(project, '.claude/skills/gamma/SKILL.md', readFileSync(join(repo, 'skills/project-packs/dev-project/skills/gamma/SKILL.md')));
  const elsewhere = tempDir('elsewhere-');
  makeDirLink(elsewhere, L('pi', 'gamma'));
  const r = addSkills(ctx, { project, names: ['gamma'] });
  assert.ok(!isLink(L('claude', 'gamma')) && existsSync(join(L('claude', 'gamma'), 'SKILL.md')));
  assert.ok(samePath(linkTarget(L('pi', 'gamma')), elsewhere));
  assert.equal(r.warnings.filter((w) => /left as it is/.test(w)).length, 2);
  assert.deepEqual(state().projects ?? {}, {});
});

test('a name linked in at least one place is recorded even when another place is skipped', () => {
  put(project, '.claude/skills/gamma/SKILL.md', 'mine\n');
  addSkills(ctx, { project, names: ['gamma'] });
  assert.ok(isLink(L('pi', 'gamma')));
  assert.deepEqual(Object.values(state().projects), [['gamma']]);
});

test('remove unlinks only the named skills and never a real folder', () => {
  put(project, '.claude/skills/own/SKILL.md', 'mine\n');
  addSkills(ctx, { project, names: ['gamma', 'delta'] });
  removeSkills(ctx, { project, names: ['gamma'] });
  assert.ok(!existsSync(L('claude', 'gamma')) && !existsSync(L('pi', 'gamma')));
  assert.ok(isLink(L('pi', 'delta')) && existsSync(join(L('claude', 'own'), 'SKILL.md')));
  assert.throws(() => removeSkills(ctx, { project, names: ['gamma'] }), /"gamma" was not added/);
  removeSkills(ctx, { project, names: 'all' });
  assert.ok(!existsSync(L('pi', 'delta')));
  assert.deepEqual(state().projects, {});
  assert.throws(() => removeSkills(ctx, { project, names: 'all' }), /no skills were added/);
});

test('a git project gets each link excluded, and the block goes with the last link', () => {
  git('init', '-q', project);
  put(project, '.git/info/exclude', '# mine\n*.tmp\n');
  addSkills(ctx, { project, names: ['gamma'] });
  const ex = readFileSync(join(project, '.git/info/exclude'), 'utf8');
  assert.match(ex, /^# mine\n\*\.tmp\n/);
  assert.ok(ex.includes('/.claude/skills/gamma\n') && ex.includes('/.pi/skills/gamma\n'));
  assert.equal(git('-C', project, 'status', '--porcelain').stdout, '');
  removeSkills(ctx, { project, names: 'all' });
  assert.equal(readFileSync(join(project, '.git/info/exclude'), 'utf8'), '# mine\n*.tmp\n');
});

test('a project in a sub-folder of a git repo, with spaces and brackets in its path', () => {
  const top = tempDir('top-');
  git('init', '-q', top);
  const sub = join(top, '我的 proj [v2]');
  mkdirSync(sub);
  addSkills(ctx, { project: sub, names: ['gamma'] });
  assert.ok(readFileSync(join(top, '.git/info/exclude'), 'utf8').includes('/我的 proj \\[v2]/.claude/skills/gamma\n'));
  assert.equal(git('-C', top, 'status', '--porcelain', '--untracked-files=all').stdout, '');
});

test('the home, a home pack folder and a folder inside the repo are refused', () => {
  mkdirSync(join(home, 'dev-project', 'x'), { recursive: true });
  mkdirSync(join(repo, 'inner'));
  for (const p of [home, join(home, 'dev-project'), join(home, 'dev-project', 'x'), join(repo, 'inner')]) {
    assert.throws(() => addSkills(ctx, { project: p, names: ['gamma'] }), /not a project folder/);
  }
});

test('a dry run reports the links and writes nothing', () => {
  const r = addSkills(ctx, { project, names: ['gamma'], dryRun: true });
  assert.ok(r.changes.some((c) => c.startsWith('link ') && c.endsWith('gamma')));
  assert.ok(!existsSync(join(project, '.claude')));
  assert.deepEqual(state().projects ?? {}, {});
});

test('the same project spelled in another case is one entry', { skip: process.platform === 'linux' }, () => {
  addSkills(ctx, { project: project.toUpperCase(), names: ['gamma'] });
  addSkills(ctx, { project: project.toLowerCase(), names: ['delta'] });
  assert.deepEqual(Object.values(state().projects), [['delta', 'gamma']]);
});

test('excludeText replaces only its own block', () => {
  assert.equal(excludeText(null, []), null);
  const a = excludeText('x\n', ['/a']);
  assert.match(a, /^x\n# >>> ai-agent-config-sync .*\n\/a\n# <<< ai-agent-config-sync\n$/);
  assert.equal(excludeText(a, ['/b']).includes('/a'), false);
  assert.equal(excludeText(a, []), 'x\n');
});

test('two projects in one git repo keep each other\'s exclude lines', () => {
  const top = tempDir('top-');
  git('init', '-q', top);
  const a = join(top, 'a');
  const b = join(top, 'b');
  mkdirSync(a);
  mkdirSync(b);
  addSkills(ctx, { project: a, names: ['gamma'] });
  addSkills(ctx, { project: b, names: ['delta'] });
  const ex = () => readFileSync(join(top, '.git/info/exclude'), 'utf8');
  for (const l of ['/a/.claude/skills/gamma\n', '/a/.pi/skills/gamma\n', '/b/.claude/skills/delta\n', '/b/.pi/skills/delta\n']) assert.ok(ex().includes(l), l);
  assert.equal(git('-C', top, 'status', '--porcelain', '--untracked-files=all').stdout, '');
  removeSkills(ctx, { project: a, names: 'all' });
  assert.ok(!ex().includes('/a/') && ex().includes('/b/.claude/skills/delta\n'));
  removeSkills(ctx, { project: b, names: 'all' });
  assert.ok(!ex().includes('ai-agent-config-sync'));
});

test('a project reached through a directory link gets git\'s own paths in the exclude', () => {
  const top = tempDir('top-');
  git('init', '-q', top);
  const real = join(top, 'proj');
  mkdirSync(real);
  const via = join(tempDir('via-'), 'proj');
  makeDirLink(real, via);
  addSkills(ctx, { project: via, names: ['gamma'] });
  const ex = readFileSync(join(top, '.git/info/exclude'), 'utf8');
  assert.ok(ex.includes('/proj/.claude/skills/gamma\n') && !ex.includes('/../'), ex);
  assert.equal(git('-C', top, 'status', '--porcelain', '--untracked-files=all').stdout, '');
});

test('a skills folder linked into the repo is skipped, and nothing is written there', () => {
  const packSkills = join(repo, 'skills/project-packs/dev-project/skills');
  makeDirLink(packSkills, join(project, '.claude', 'skills'));
  const r = addSkills(ctx, { project, names: ['delta'] });
  assert.ok(!existsSync(join(packSkills, 'delta')));
  assert.ok(r.warnings.some((w) => w.includes(join(project, '.claude', 'skills')) && /into the repo/.test(w)));
  assert.ok(isLink(L('pi', 'delta')));
});

const update = () => runInstall(ctx, { agents: ['claude', 'pi'], packs: ['dev'] });

test('update relinks a project skill that moved in the repo and drops one that was deleted', () => {
  update();
  addSkills(ctx, { project, names: ['gamma', 'delta'] });
  renameSync(join(repo, 'skills/project-packs/dev-project/skills/gamma'), join(repo, 'skills/project-packs/dev-project/frontend/skills/gamma'));
  rmSync(join(repo, 'skills/project-packs/dev-project/frontend/skills/delta'), { recursive: true });
  const r = update();
  assert.ok(samePath(linkTarget(L('pi', 'gamma')), join(repo, 'skills/project-packs/dev-project/frontend/skills/gamma')));
  assert.ok(!existsSync(L('pi', 'delta')) && !isLink(L('pi', 'delta')));
  assert.ok(r.notes.some((n) => /delta: no longer in the repo/.test(n)));
  assert.deepEqual(Object.values(state().projects), [['gamma']]);
});

test('a project skill that became global is dropped from the project', () => {
  update();
  addSkills(ctx, { project, names: ['gamma'] });
  renameSync(join(repo, 'skills/project-packs/dev-project/skills/gamma'), join(repo, 'skills/global/gamma'));
  // The catalog needs gamma too, or checkRepo refuses the run.
  const catalog = JSON.parse(readFileSync(join(repo, 'skills/global/catalog.json'), 'utf8'));
  catalog.skills.gamma = { category: 'process', tagline: 'Gamma tagline' };
  writeFileSync(join(repo, 'skills/global/catalog.json'), JSON.stringify(catalog));
  const r = update();
  assert.ok(!isLink(L('claude', 'gamma')));
  assert.ok(r.notes.some((n) => /gamma: now a global skill/.test(n)));
});

test('uninstalling one agent removes only its project links, and the exclude block keeps the rest', () => {
  update();
  git('init', '-q', project);
  addSkills(ctx, { project, names: ['gamma'] });
  runInstall(ctx, { agents: ['pi'], packs: ['dev'], uninstall: true });
  assert.ok(!existsSync(L('pi', 'gamma')) && isLink(L('claude', 'gamma')));
  const ex = readFileSync(join(project, '.git/info/exclude'), 'utf8');
  assert.ok(ex.includes('/.claude/skills/gamma') && !ex.includes('/.pi/skills/gamma'));
});

test('update carries on past a project it cannot sync, and saves the state', () => {
  update();
  const bad = tempDir('harness-bad-');
  addSkills(ctx, { project: bad, names: ['gamma'] });
  addSkills(ctx, { project, names: ['gamma', 'delta'] });
  removeLink(join(bad, '.pi', 'skills', 'gamma'));
  rmSync(join(bad, '.pi'), { recursive: true });
  put(bad, '.pi', 'a file, not a folder\n');
  rmSync(join(repo, 'skills/project-packs/dev-project/frontend/skills/delta'), { recursive: true });
  const r = update();
  assert.ok(r.warnings.some((w) => w.includes(join(bad, '.pi'))), r.warnings.join('\n'));
  assert.ok(isLink(join(bad, '.claude', 'skills', 'gamma')));
  assert.ok(!isLink(L('pi', 'delta')) && isLink(L('pi', 'gamma')));
  assert.deepEqual(Object.values(state().projects), [['gamma'], ['gamma']]);
});

test('uninstalling every agent keeps the project records and says nothing about tracking', () => {
  update();
  addSkills(ctx, { project, names: ['gamma'] });
  const r = runInstall(ctx, { agents: ['claude', 'pi'], packs: ['dev'], uninstall: true });
  assert.ok(!existsSync(L('claude', 'gamma')) && !existsSync(L('pi', 'gamma')));
  assert.ok(!r.notes.some((n) => /no longer tracked/.test(n)), r.notes.join('\n'));
  assert.deepEqual(Object.values(state().projects), [['gamma']]);
});

test('a project folder that is gone is reported, not fatal, and remove all clears it', () => {
  update();
  addSkills(ctx, { project, names: ['gamma'] });
  rmSync(project, { recursive: true });
  assert.ok(update().warnings.some((w) => /project folder is gone/.test(w)));
  assert.equal(Object.keys(state().projects).length, 1);
  removeSkills(ctx, { project, names: 'all' });
  assert.deepEqual(state().projects, {});
});

test('doctor reports a project link that went missing', async () => {
  update();
  addSkills(ctx, { project, names: ['gamma'] });
  removeLink(L('pi', 'gamma'));
  const found = await doctor(ctx);
  assert.ok(found.some((f) => f.msg.includes('update would make') && f.msg.includes(L('pi', 'gamma'))));
});

test('update says when a project skill stops being tracked because every place is taken', () => {
  update();
  addSkills(ctx, { project, names: ['gamma'] });
  for (const a of ['claude', 'pi']) {
    removeLink(L(a, 'gamma'));
    put(project, `${a === 'claude' ? '.claude' : '.pi'}/skills/gamma/SKILL.md`, 'mine\n');
  }
  const r = update();
  assert.ok(existsSync(join(L('claude', 'gamma'), 'SKILL.md')) && existsSync(join(L('pi', 'gamma'), 'SKILL.md')));
  assert.ok(r.notes.some((n) => /gamma: no place in .* could be linked; no longer tracked/.test(n)), r.notes.join('\n'));
  assert.deepEqual(state().projects ?? {}, {});
});

test('an add whose every place is blocked gives no "no longer tracked" note', () => {
  put(project, '.claude/skills/gamma/SKILL.md', 'mine\n');
  put(project, '.pi/skills/gamma/SKILL.md', 'mine\n');
  const r = addSkills(ctx, { project, names: ['gamma'] });
  assert.equal(r.warnings.filter((w) => /left as it is/.test(w)).length, 2);
  assert.ok(!r.notes.some((n) => /no longer tracked/.test(n)));
});
