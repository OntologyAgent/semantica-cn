// Fails unless the two language resources have exactly the same key set, no
// empty string, and every `t('…')` key used in src/ exists in both.
// Usage: node scripts/check-i18n.mjs   (non-zero exit lists the differences)
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(fileURLToPath(import.meta.url), '..', '..');
const resources = { en: 'src/i18n/en.json', zh: 'src/i18n/zh.json' };

function flatten(value, prefix = '', out = new Map()) {
  if (typeof value === 'string') {
    out.set(prefix.slice(0, -1), value);
  } else if (value && typeof value === 'object') {
    const entries = Object.entries(value);
    if (entries.length === 0) out.set(prefix.slice(0, -1), '');
    for (const [key, child] of entries) flatten(child, `${prefix}${key}.`, out);
  } else {
    out.set(prefix.slice(0, -1), String(value));
  }
  return out;
}

function walk(dir, out = []) {
  for (const name of readdirSync(dir)) {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) walk(path, out);
    else if (/\.(ts|tsx)$/.test(name) && !name.endsWith('.d.ts')) out.push(path);
  }
  return out;
}

const problems = [];
const flat = {};
for (const [lang, file] of Object.entries(resources)) {
  const parsed = JSON.parse(readFileSync(join(root, file), 'utf8'));
  if (!parsed || typeof parsed.translation !== 'object') {
    problems.push(`${lang}: missing root key "translation"`);
    continue;
  }
  flat[lang] = flatten(parsed.translation);
}

if (flat.en && flat.zh) {
  const enKeys = [...flat.en.keys()].sort();
  const zhKeys = [...flat.zh.keys()].sort();
  for (const key of enKeys) if (!flat.zh.has(key)) problems.push(`zh is missing key: ${key}`);
  for (const key of zhKeys) if (!flat.en.has(key)) problems.push(`zh has an extra key: ${key}`);
  for (const [lang, map] of Object.entries(flat)) {
    for (const [key, value] of map) {
      if (typeof value !== 'string' || value.trim() === '') problems.push(`${lang}: empty string for ${key}`);
    }
  }
  // Placeholders must agree too ({{name}}).
  for (const key of enKeys) {
    if (!flat.zh.has(key)) continue;
    const names = (text) => [...text.matchAll(/{{\s*([a-zA-Z0-9_]+)\s*}}/g)].map((m) => m[1]).sort();
    if (names(flat.en.get(key)).join() !== names(flat.zh.get(key)).join()) {
      problems.push(`placeholders differ for ${key}`);
    }
  }
}

let used = 0;
for (const file of walk(join(root, 'src'))) {
  // Comments are not code: a `t('…')` inside a comment must not count.
  const text = readFileSync(file, 'utf8').replace(/\/\*[\s\S]*?\*\//g, '').replace(/(^|[^:])\/\/.*$/gm, '$1');
  const pattern = /\bt\(\s*(['"])((?:[^'"\\]|\\.)*)\1/g;
  for (const match of text.matchAll(pattern)) {
    used += 1;
    const key = match[2];
    if (flat.en && !flat.en.has(key)) problems.push(`${relative(root, file)}: key ${key} not in en`);
    if (flat.zh && !flat.zh.has(key)) problems.push(`${relative(root, file)}: key ${key} not in zh`);
  }
}

if (used === 0) problems.push('no t("…") calls found under src/ — the scan found nothing to check');
if (problems.length) {
  console.error(`check-i18n: ${problems.length} problem(s)`);
  for (const problem of problems) console.error(`  - ${problem}`);
  process.exit(1);
}
console.log(`check-i18n: ${flat.en.size} keys in both resources, ${used} keys used in src/ all present`);
