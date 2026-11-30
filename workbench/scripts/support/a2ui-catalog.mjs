// Build-time half of the catalog rule (WP05 T025 step 6). It mirrors
// `semantica/workbench/a2ui/core.py` exactly — the same merge, the same
// canonical JSON, the same SHA-256 — so that the hash the frontend builds in
// equals the one the backend serves. Two hash cross-check tests (`npm run
// test:a2ui`, `pytest tests/workbench/a2ui`) fail when the two sides drift.
//
// Plain Node, no Vite: the Vite config turns the result into a virtual module,
// and the unit tests import this file directly.
import { createHash } from 'node:crypto';
import { readFileSync, readdirSync, existsSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const CATALOG_ID = 'https://semantica.dev/a2ui/ontology-workbench/v1';
export const PROTOCOL_VERSION = '1.0';
export const BASIC_CATALOG_ID =
  'https://a2ui.org/specification/v1_0/catalogs/basic/catalog.json';

const DOCUMENT_KEYS = new Set([
  '$schema',
  '$id',
  'title',
  'description',
  'instructions',
  'catalogId',
  'protocolVersion',
]);
const MERGED_KEYS = ['components', 'functions', 'messages'];
const NAME = /^[A-Za-z][A-Za-z0-9]*$/;
const MESSAGE_ID = /^[a-z][A-Za-z0-9]*(\.[a-z][A-Za-z0-9]*)+$/;

/** The repository root this file lives in (`<repo>/workbench/scripts/support`). */
export const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../..');

/** `<repo>/semantica/workbench` — where `a2ui/catalog.json` lives. */
export function defaultPackageDir() {
  return path.join(REPO_ROOT, 'semantica', 'workbench');
}

export class CatalogError extends Error {
  constructor(message) {
    super(message);
    this.name = 'CatalogError';
  }
}

function mapping(where, value) {
  if (!value || typeof value !== 'object' || Array.isArray(value)) {
    throw new CatalogError(`${where}: must be a mapping`);
  }
  return value;
}

function checkDefinition(where, name, definition, component) {
  if (!NAME.test(name)) throw new CatalogError(`${where}: '${name}' is not a valid name`);
  const body = mapping(`${where}.${name}`, definition);
  const properties = mapping(`${where}.${name}.properties`, body.properties);
  const [key, constant] = component ? ['component', name] : ['@call', name];
  if (properties?.[key]?.const !== constant) {
    throw new CatalogError(`${where}.${name}: properties.${key}.const must be '${constant}'`);
  }
}

/** Compare strings by code point, as Python's `sorted()` does. */
function byCodePoint(a, b) {
  const ia = [...a].map((c) => c.codePointAt(0));
  const ib = [...b].map((c) => c.codePointAt(0));
  for (let i = 0; i < Math.min(ia.length, ib.length); i += 1) {
    if (ia[i] !== ib[i]) return ia[i] - ib[i];
  }
  return ia.length - ib.length;
}

/**
 * Merge catalog documents (in the order given) into the canonical form:
 * `{catalogId, protocolVersion, components: [...], functions: [...], messages: {...}}`,
 * arrays sorted by name, every component and function carrying its `name`.
 * Order-independent; a duplicate name is an error, never a silent override.
 */
export function mergeDocuments(documents) {
  const merged = {
    catalogId: CATALOG_ID,
    protocolVersion: PROTOCOL_VERSION,
    components: {},
    functions: {},
    messages: {},
  };
  const seen = { components: {}, functions: {}, messages: {} };
  for (const [where, document] of documents) {
    const doc = mapping(where, document);
    const unknown = Object.keys(doc).filter((k) => !DOCUMENT_KEYS.has(k) && !MERGED_KEYS.includes(k));
    if (unknown.length) throw new CatalogError(`${where}: unknown top-level keys [${unknown.sort().join(', ')}]`);
    for (const key of ['catalogId', 'protocolVersion']) {
      if (key in doc && doc[key] !== merged[key]) {
        throw new CatalogError(`${where}: ${key} is '${doc[key]}', the catalog says '${merged[key]}'`);
      }
    }
    for (const key of MERGED_KEYS) {
      const section = mapping(`${where}.${key}`, key in doc ? doc[key] : {});
      for (const name of Object.keys(section)) {
        if (name in seen[key]) {
          throw new CatalogError(`${where}.${key}.${name}: already declared in ${seen[key][name]}`);
        }
        if (key === 'messages') {
          if (!MESSAGE_ID.test(name)) {
            throw new CatalogError(`${where}.messages.${name}: message ids are dotted lowercase`);
          }
          mapping(`${where}.messages.${name}`, section[name]);
        } else {
          checkDefinition(`${where}.${key}`, name, section[name], key === 'components');
        }
        seen[key][name] = where;
        merged[key][name] = key === 'messages' ? section[name] : { name, ...section[name] };
      }
    }
  }
  for (const key of ['components', 'functions']) {
    merged[key] = Object.keys(merged[key]).sort(byCodePoint).map((name) => merged[key][name]);
  }
  merged.messages = Object.fromEntries(Object.keys(merged.messages).sort(byCodePoint).map((n) => [n, merged.messages[n]]));
  return merged;
}

/** Canonical JSON: sorted keys at every level, no whitespace, UTF-8 (WP02's one rule). */
export function canonicalJson(value) {
  const walk = (v) => {
    if (v === null || typeof v !== 'object') return v;
    if (Array.isArray(v)) return v.map(walk);
    const out = {};
    for (const key of Object.keys(v).sort(byCodePoint)) out[key] = walk(v[key]);
    return out;
  };
  return Buffer.from(JSON.stringify(walk(value)), 'utf8');
}

export function sha256Hex(bytes) {
  return createHash('sha256').update(bytes).digest('hex');
}

export function catalogSha256(merged) {
  return sha256Hex(canonicalJson(merged));
}

/** Read `a2ui/catalog.json` (required) and `a2ui/cards/*.json` (optional) under `packageDir`. */
export function readCatalogFiles(packageDir = defaultPackageDir()) {
  const main = path.join(packageDir, 'a2ui', 'catalog.json');
  if (!existsSync(main)) throw new CatalogError('a2ui/catalog.json: the catalog file is missing');
  const read = (file) => {
    let text;
    try {
      text = readFileSync(file, 'utf8');
    } catch (error) {
      throw new CatalogError(`${path.basename(file)}: cannot be read (${error.code ?? error.name})`);
    }
    let document;
    try {
      document = JSON.parse(text);
    } catch (error) {
      throw new CatalogError(`${path.basename(file)}: ${error.message}`);
    }
    if (!document || typeof document !== 'object' || Array.isArray(document)) {
      throw new CatalogError(`${path.basename(file)}: a catalog document is a JSON object`);
    }
    return document;
  };
  const documents = [['catalog.json', read(main)]];
  const cards = path.join(packageDir, 'a2ui', 'cards');
  if (existsSync(cards)) {
    for (const name of readdirSync(cards).filter((n) => n.endsWith('.json')).sort(byCodePoint)) {
      documents.push([`cards/${name}`, read(path.join(cards, name))]);
    }
  }
  return documents;
}

/** `{ merged, sha256 }` — what the build embeds and the app compares with the server. */
export function buildCatalog(packageDir = defaultPackageDir()) {
  const merged = mergeDocuments(readCatalogFiles(packageDir));
  return { merged, sha256: catalogSha256(merged) };
}
