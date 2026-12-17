// Workspace copies for clients that confine skills to the workspace root.
import { cpSync, existsSync, lstatSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, readlinkSync, renameSync, rmSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { basename, dirname, join } from 'node:path';
import { inside, isLink, realPath, resolvesInto, samePath } from './platform.mjs';
import { hashValue } from './util.mjs';

const STAMP = '.ai-agent-config-sync-copy';
const GENERATED = new Set(['.git', '__pycache__', 'node_modules', STAMP]);
const DIGEST = /^[a-f\d]{16}$/;

const copyPath = (file) => join(realPath(dirname(file)), basename(file));
export const skillCopyId = (file) => `antigravity:skill:${copyPath(file)}`;

export function insideSkillWorkspace(dir) {
  const workspace = dirname(dirname(dir));
  return !existsSync(workspace) || resolvesInto(workspace, dir);
}

function inventory(root, source = false) {
  const items = [];
  function walk(dir, prefix) {
    const entries = readdirSync(dir, { withFileTypes: true }).sort((a, b) => a.name < b.name ? -1 : 1);
    for (const entry of entries) {
      if (entry.name === '__pycache__' || (source ? GENERATED.has(entry.name) : !prefix && entry.name === STAMP)) continue;
      const path = prefix + entry.name;
      const kind = entry.isDirectory() ? 'dir' : entry.isFile() ? 'file' : entry.isSymbolicLink() ? 'link' : 'other';
      items.push([path, kind]);
      if (kind === 'dir') walk(join(dir, entry.name), `${path}/`);
    }
  }
  walk(root, '');
  return items;
}

function fingerprint(root, items) {
  return hashValue(items.map(([name, kind]) => {
    if (kind === 'link') return [name, kind, readlinkSync(join(root, name))];
    if (kind !== 'file') return [name, kind];
    const file = join(root, name);
    const digest = createHash('sha256').update(readFileSync(file)).digest('hex');
    return [name, kind, lstatSync(file).mode & 0o111, digest];
  }));
}

function stamp(file, last) {
  const marker = join(file, STAMP);
  // A foreign directory, symlink or file is a conflict even if its visible skill looks identical.
  if (isLink(file) || !existsSync(marker) || !lstatSync(marker).isFile()) return null;
  const [layout, hash, origin] = readFileSync(marker, 'utf8').trim().split('\n');
  if (!DIGEST.test(layout) || !DIGEST.test(hash)) return null;
  // Early copies used the two hashes alone. The recorded state establishes their ownership.
  if (!origin) return last?.hash === hash ? { layout, hash } : null;
  try {
    const { target, source } = JSON.parse(origin);
    return typeof target === 'string' && samePath(target, copyPath(file)) ? { layout, hash, source } : null;
  } catch { return null; }
}

function currentCopy(file, last) {
  if (!existsSync(file) && !isLink(file)) return null;
  const record = stamp(file, last);
  if (!record) return 'unmanaged';
  const items = inventory(file);
  // Compare names and types first so an unexpected local file is never opened for hashing.
  return record.layout === hashValue(items) ? fingerprint(file, items) : 'different layout';
}

export function hasSkillCopy(file, run) {
  const last = run.state.entries[skillCopyId(file)];
  return existsSync(file) && Boolean(last?.hash || stamp(file, last));
}

function writeStamp(dir, { layout, hash }, target, source) {
  writeFileSync(join(dir, STAMP), `${layout}\n${hash}\n${JSON.stringify({ target, source })}\n`);
}

function replace(ctx, file, src, expected, current, last, run) {
  mkdirSync(dirname(file), { recursive: true });
  const stage = mkdtempSync(join(dirname(file), '.harness-copy-'));
  const next = join(stage, 'next');
  const previous = join(stage, 'previous');
  let clean = true;
  try {
    if (src) {
      cpSync(src, next, { recursive: true, verbatimSymlinks: true, filter: (path) => path === src || !GENERATED.has(basename(path)) });
      const items = inventory(next);
      if (fingerprint(next, items) !== expected) throw new Error(`${src} changed while copying`);
      writeStamp(next, { layout: hashValue(items), hash: expected }, copyPath(file), realPath(src));
    }
    if (currentCopy(file, last) !== current) throw new Error(`${file} changed while syncing`);
    if (current !== null && !isLink(file)) {
      const target = realPath(file);
      const repo = realPath(ctx.repo);
      if (samePath(target, repo) || inside(target, repo)) throw new Error(`skill copy contains the repo: ${file}`);
    }
    if (current !== null) renameSync(file, previous);
    if (src) {
      try { renameSync(next, file); } catch (error) {
        if (current !== null) {
          clean = false;
          renameSync(previous, file);
          clean = true;
        }
        throw error;
      }
    }
  } finally {
    if (clean) {
      try { rmSync(stage, { recursive: true, force: true }); } catch (error) { run.warn(`could not clean ${stage}: ${error.message}`); }
    } else run.warn(`previous copy retained at ${previous}`);
  }
}

export function syncSkillCopy(ctx, { file, src, project = false }, run) {
  if (resolvesInto(ctx.repo, dirname(file))) throw new Error(`skill copy folder leads into the repo: ${dirname(file)}`);
  if (!insideSkillWorkspace(dirname(file))) throw new Error(`skill copy folder resolves outside its workspace: ${dirname(file)}`);
  const id = skillCopyId(file);
  const last = run.state.entries[id];
  const current = currentCopy(file, last);
  if (!src && project && current !== last?.hash) {
    if (last?.hash && current !== null) run.note(`kept modified workspace skill ${file}`);
    if (!run.dryRun) delete run.state.entries[id];
    return false;
  }
  const desired = src ? fingerprint(src, inventory(src, true)) : null;
  const label = `${src ? 'copy' : 'remove-copy'} ${file}`;
  const changed = run.step(id, { agent: 'antigravity', kind: 'skill-copy', file, project }, current, desired, label);
  if (!changed) {
    if (src && current === desired) {
      const record = stamp(file, last);
      const source = realPath(src);
      if (record?.source !== source) {
        run.change(`record copy source ${file}`);
        if (!run.dryRun) writeStamp(file, record, copyPath(file), source);
      }
      return true;
    }
    return Boolean(src && hasSkillCopy(file, run));
  }
  if (run.dryRun) return Boolean(src);
  try {
    replace(ctx, file, src, desired, current, last, run);
    return Boolean(src);
  } catch (error) {
    if (last) run.state.entries[id] = last;
    else delete run.state.entries[id];
    run.report.changes.pop();
    throw error;
  }
}
