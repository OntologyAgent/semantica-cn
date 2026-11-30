// Build-time half of the catalog rule (WP05 T025 step 6): the same merge, the
// same canonical JSON and the same SHA-256 as `semantica/workbench/a2ui/core.py`,
// so that the hash the frontend builds in equals the one the backend serves.
// Equivalence holds by construction, not by luck: both sides refuse the values
// whose serialization differs between Python and JavaScript (non-integer
// numbers, integers beyond 2^53-1, lone surrogates), and this serializer writes
// the JSON text itself from code-point-sorted keys — it never relies on
// JavaScript object property order (which puts integer-like keys first). Two
// cross-checks fail when the sides drift: the golden hash and the tricky
// document fixture (`npm run test:a2ui`, `pytest tests/workbench/a2ui`).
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
/** Integers beyond this lose precision in JSON.parse. */
export const MAX_SAFE_INTEGER = 2 ** 53 - 1;
/** A high surrogate not followed by a low one, or a low one not preceded by a high one — a valid pair (any emoji) does not match. */
const LONE_SURROGATE = /[\ud800-\udbff](?![\udc00-\udfff])|(^|[^\ud800-\udbff])(?=[\udc00-\udfff])/;
/** A number token written as a non-integer (`1.0`, `1e16`), which JSON.parse would silently turn into an integer. */
const NON_INTEGER_NUMBER = /-?(?:0|[1-9]\d*)(?:\.\d+|e[+-]?\d+)/i;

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
    checkJsonValue(where, doc);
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

/**
 * Refuse values whose canonical JSON Python would not reproduce: non-integer
 * numbers, integers beyond 2^53-1, strings with a lone surrogate. Mirrors
 * `_check_json_value` in core.py.
 */
export function checkJsonValue(where, value) {
  if (value === null || typeof value === 'boolean') return;
  if (typeof value === 'number') {
    if (!Number.isInteger(value)) throw new CatalogError(`${where}: non-integer number ${value} cannot be hashed on both sides`);
    if (Math.abs(value) > MAX_SAFE_INTEGER) throw new CatalogError(`${where}: integer ${value} is beyond 2^53-1`);
    return;
  }
  if (typeof value === 'string') {
    if (LONE_SURROGATE.test(value)) throw new CatalogError(`${where}: lone surrogate in string`);
    return;
  }
  if (Array.isArray(value)) {
    value.forEach((item, index) => checkJsonValue(`${where}[${index}]`, item));
    return;
  }
  if (typeof value === 'object') {
    for (const key of Object.keys(value)) {
      if (LONE_SURROGATE.test(key)) throw new CatalogError(`${where}: lone surrogate in key`);
      checkJsonValue(`${where}.${key}`, value[key]);
    }
    return;
  }
  throw new CatalogError(`${where}: unsupported value of type ${typeof value}`);
}

/**
 * Reject, in the raw JSON text, every number token written as a non-integer
 * (`1.0`, `1e16`, `-0.0`): JSON.parse has already turned them into integers
 * by the time the value check sees them, while Python keeps them as floats.
 * Walks the text outside string literals only.
 */
export function assertIntegerNumberTokens(text, where) {
  let inString = false;
  for (let i = 0; i < text.length; i += 1) {
    const ch = text[i];
    if (inString) {
      if (ch === '\\') i += 1;
      else if (ch === '"') inString = false;
      continue;
    }
    if (ch === '"') {
      inString = true;
      continue;
    }
    if (ch === '-' || (ch >= '0' && ch <= '9')) {
      const token = text.slice(i).match(/^-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?/)?.[0] ?? '';
      if (NON_INTEGER_NUMBER.test(token)) {
        throw new CatalogError(`${where}: non-integer number ${token} cannot be hashed on both sides`);
      }
      i += token.length - 1;
    }
  }
}

/**
 * Canonical JSON as text (WP02's one rule): keys sorted by code point at every
 * level, no whitespace, UTF-8. Written directly, so JavaScript's property
 * order (integer-like keys first) never shows up in the bytes.
 */
export function canonicalJson(value) {
  const parts = [];
  const write = (v) => {
    if (v === null || typeof v === 'boolean') {
      parts.push(String(v));
      return;
    }
    if (typeof v === 'number') {
      if (!Number.isInteger(v) || Math.abs(v) > MAX_SAFE_INTEGER) {
        throw new CatalogError(`non-integer or unsafe number ${v} cannot be hashed on both sides`);
      }
      parts.push(String(v));
      return;
    }
    if (typeof v === 'string') {
      if (LONE_SURROGATE.test(v)) throw new CatalogError('lone surrogate in string');
      parts.push(JSON.stringify(v));
      return;
    }
    if (Array.isArray(v)) {
      parts.push('[');
      v.forEach((item, index) => {
        if (index > 0) parts.push(',');
        write(item);
      });
      parts.push(']');
      return;
    }
    if (typeof v === 'object') {
      parts.push('{');
      const keys = Object.keys(v).sort(byCodePoint);
      keys.forEach((key, index) => {
        if (LONE_SURROGATE.test(key)) throw new CatalogError('lone surrogate in key');
        if (index > 0) parts.push(',');
        parts.push(`${JSON.stringify(key)}:`);
        write(v[key]);
      });
      parts.push('}');
      return;
    }
    throw new CatalogError(`unsupported value of type ${typeof v}`);
  };
  write(value);
  return Buffer.from(parts.join(''), 'utf8');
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
    const where = path.basename(file);
    assertIntegerNumberTokens(text, where);
    // Values JSON.parse keeps but Python would not reproduce (lone surrogates,
    // unsafe integers) are refused at load time here, as loader.py does.
    checkJsonValue(where, document);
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
