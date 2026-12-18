import { join } from 'node:path';
import { isObj, readJson } from './util.mjs';
import { hasCodexPermissionProfile } from './toml.mjs';

export const PERSONAL_PROFILE = 'personal';

const families = { astra: 'Astra', sol: 'Sol' };
const permissionProfiles = { 'read-only': ':read-only', 'workspace-write': ':workspace', 'danger-full-access': ':danger-full-access' };
const isText = (value) => typeof value === 'string' && Boolean(value.trim());
const family = (name) => typeof name === 'string' && Object.hasOwn(families, name);
const reasoning = (level) => typeof level === 'string' && /^(none|minimal|low|medium|high|xhigh|max|ultra|persistent)$/.test(level);
const modelSlug = (slug) => typeof slug === 'string' ? /^gpt-(\d+(?:\.\d+)*)-(astra|sol)$/.exec(slug) : null;

const fields = {
  claude: {
    model: isText,
    effortLevel: isText,
    'permissions.defaultMode': isText,
    skipDangerousModePermissionPrompt: (value) => typeof value === 'boolean',
  },
  codex: {
    model: family,
    model_reasoning_effort: reasoning,
    approval_policy: isText,
    sandbox_mode: (value) => isText(value) && Object.hasOwn(permissionProfiles, value),
    'tui.keymap.chat.open_presets': (value) => isText(value) || (Array.isArray(value) && value.every(isText)),
    fallback_models: (value) => isObj(value) && Object.keys(value).length === Object.keys(families).length
      && Object.entries(value).every(([name, slug]) => modelSlug(slug)?.[2] === name),
    presets: (value) => isObj(value) && Object.entries(value).every(([digit, preset]) => (
      /^[0-9]$/.test(digit) && isObj(preset) && Object.keys(preset).length === 2
      && family(preset.family) && reasoning(preset.reasoning)
    )),
  },
};

export const PROFILE_AGENTS = Object.keys(fields);

const entry = (agent, key, value) => ({ id: `${agent}:profile:${key}`, path: key.split('.'), value });

// The manifest is a small allowlist of user preferences. It is never generated from a user's config.
export function loadPersonalProfile(repo) {
  const file = join(repo, 'profiles', 'personal.json');
  const data = readJson(file);
  if (!isObj(data) || Object.keys(data).some((agent) => !Object.hasOwn(fields, agent))) {
    throw new Error(`${file}: expected an object with Claude and Codex preferences`);
  }
  for (const agent of PROFILE_AGENTS) {
    if (!isObj(data[agent])) throw new Error(`${file}: ${agent} must be an object`);
    for (const [key, value] of Object.entries(data[agent])) {
      if (!Object.hasOwn(fields[agent], key)) throw new Error(`${file}: ${agent} has an unsupported preference key`);
      if (!fields[agent][key](value)) throw new Error(`${file}: invalid value for ${agent}.${key}`);
    }
  }
  for (const key of ['model', 'model_reasoning_effort', 'fallback_models', 'presets']) {
    if (!Object.hasOwn(data.codex, key)) throw new Error(`${file}: missing codex.${key}`);
  }
  return data;
}

export function claudePreferences(settings) {
  return Object.entries(settings).map(([key, value]) => entry('claude', key, value));
}

// Codex refreshes this catalog for the signed-in account. Reading it keeps update
// and its dry run offline, with the same model choices and no changes to the cache.
function availableModels(home) {
  let catalog;
  try { catalog = readJson(join(home, '.codex', 'models_cache.json')); } catch { return []; }
  if (!Array.isArray(catalog?.models)) return [];
  const models = [];
  for (const model of catalog.models) {
    const slug = modelSlug(model?.slug);
    if (slug && model.visibility === 'list' && Array.isArray(model.supported_reasoning_levels)) {
      models.push({ slug: slug[0], version: slug[1], family: slug[2], levels: model.supported_reasoning_levels.map((level) => level?.effort) });
    }
  }
  return models.sort((a, b) => b.version.localeCompare(a.version, 'en', { numeric: true }));
}

export function codexPreferences(home, profile, run) {
  const { model, presets, fallback_models: fallback, ...config } = profile;
  // Codex shares the session model across modes, but Plan has its own effort default.
  config.plan_mode_reasoning_effort = config.model_reasoning_effort;
  const previous = run.state.codexProfileModels;
  if (config.sandbox_mode && (run.state.entries['codex:profile:default_permissions']
    || hasCodexPermissionProfile(join(home, '.codex', 'config.toml')))) {
    config.default_permissions = permissionProfiles[config.sandbox_mode];
    delete config.sandbox_mode;
  }
  const catalog = availableModels(home);
  const wanted = [{ family: model, reasoning: config.model_reasoning_effort }, ...Object.values(presets)];
  const models = {};
  const missing = [];
  for (const name of new Set(wanted.map((choice) => choice.family))) {
    const levels = wanted.filter((choice) => choice.family === name).map((choice) => choice.reasoning);
    const latest = catalog.find((m) => m.family === name && levels.every((level) => m.levels.includes(level)));
    if (!latest) missing.push(families[name]);
    const last = modelSlug(previous?.[name])?.[2] === name ? previous[name] : fallback[name];
    models[name] = latest?.slug ?? last;
  }
  if (missing.length) run.warn(`Codex model catalog has no compatible ${missing.join(' or ')}. Using last known models or profile defaults.`);
  const settings = Object.entries({ model: models[model], ...config }).map(([key, value]) => entry('codex', key, value));
  for (const [digit, preset] of Object.entries(presets)) {
    const slug = models[preset.family];
    const version = modelSlug(slug)[1];
    settings.push({
      ...entry('codex', `tui.presets.${digit}`, {
        input: `/model ${slug} --reasoning=${preset.reasoning}`,
        label: `${version} ${families[preset.family]} ${preset.reasoning}`,
      }),
      keys: ['input', 'label'],
    });
  }
  return { settings, models };
}
