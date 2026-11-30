#!/usr/bin/env node
// Accessibility scan matrix: page × reachable state × width (375 / 768 / 1024 /
// 1440), on the REAL application. Every cell runs axe with the WCAG 2.x A and AA
// rule tags of the installed axe version, plus the measurement script's overflow
// and focus-occlusion checks.
//
//   node scripts/a11y-scan.mjs [--assert] [--shoot] [--widths 375,768,1024,1440] [--browser chromium]
//
// serious or critical axe impact, any overflow, any covered focus → a failure.
// `--assert` makes failures exit 1. `--shoot` writes a PNG per cell to
// screenshots/a11y/ (not committed). Later work packages append to MATRIX.
import { mkdirSync } from 'node:fs';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

import AxeBuilder from '@axe-core/playwright';
import axe from 'axe-core';

import { measureCell } from './measure.js';
import { openSession } from './support/session.mjs';

/** The pages and the states reachable by address. `gate` cells stay on the key gate. */
export const MATRIX = [
  { path: '/', gate: true, state: null, label: 'key-gate' },
  { path: '/', gate: true, state: 'invalid', label: 'key-gate-invalid' },
  { path: '/', state: null, label: 'overview' },
  { path: '/', state: 'loading', label: 'overview' },
  { path: '/', state: 'error', label: 'overview' },
  { path: '/', state: 'empty', label: 'overview' },
  { path: '/', state: 'forbidden', label: 'overview' },
  { path: '/', state: 'offline', label: 'overview' },
  { path: '/', state: 'not-delivered', label: 'overview' },
  { path: '/projects', state: null, label: 'not-delivered' },
  { path: '/ontology', state: null, label: 'not-delivered' },
  { path: '/quality', state: null, label: 'not-delivered' },
  { path: '/versions', state: null, label: 'not-delivered' },
  { path: '/console', state: null, label: 'not-delivered' },
  { path: '/governance', state: null, label: 'not-delivered' },
  { path: '/nowhere', state: null, label: 'not-found' },
  // WP05: the #dev page (same page at /dev), with its card rendered
  { path: '/dev', state: null, label: 'dev' },
];

const DEFAULT_WIDTHS = [375, 768, 1024, 1440];
const FAILING_IMPACT = new Set(['serious', 'critical']);
const here = fileURLToPath(new URL('.', import.meta.url));

/** WCAG 2.x A / AA tags as the installed axe names them (printed with the results). */
function wcagTags() {
  const tags = new Set(axe.getRules().flatMap((rule) => rule.tags));
  return [...tags].filter((tag) => /^wcag2\d*aa?$/.test(tag)).sort();
}

function parseArgs(argv) {
  const options = { assert: false, shoot: false, widths: DEFAULT_WIDTHS, browser: 'chromium', only: null };
  for (let index = 0; index < argv.length; index += 1) {
    const arg = argv[index];
    if (arg === '--assert') options.assert = true;
    else if (arg === '--shoot') options.shoot = true;
    else if (arg === '--widths') options.widths = argv[++index].split(',').map(Number);
    else if (arg === '--browser') options.browser = argv[++index];
    else if (arg === '--only') options.only = new RegExp(argv[++index]);
  }
  return options;
}

/** One cell: axe + measurement. Returns `{ cell, axe: [...violations], violations: [...strings] }`. */
export async function scanCell(session, entry, width, { shoot = false, shootDir = null } = {}) {
  const { page } = session;
  const cell = { ...entry, width };
  const measured = await measureCell(session, cell);
  const axeResults = await new AxeBuilder({ page }).withTags(wcagTags()).analyze();
  const serious = axeResults.violations.filter((violation) => FAILING_IMPACT.has(violation.impact ?? ''));
  const violations = [...measured.violations];
  for (const violation of axeResults.violations) {
    const where = violation.nodes.map((node) => node.target.join(' ')).slice(0, 3).join(', ');
    const line = `axe ${violation.impact ?? 'unknown'} ${violation.id}: ${violation.help} (${violation.nodes.length}) at ${where}`;
    if (FAILING_IMPACT.has(violation.impact ?? '')) violations.push(line);
  }
  if (shoot) {
    const dir = shootDir ?? resolve(here, '../screenshots/a11y');
    mkdirSync(dir, { recursive: true });
    const pageName = entry.gate ? `gate-${entry.label}` : entry.path === '/' ? 'overview' : entry.path.slice(1);
    const name = `${pageName}-${entry.state ?? 'default'}-${width}.png`;
    await page.screenshot({ path: resolve(dir, name), fullPage: true });
  }
  return { cell, measured, axe: axeResults.violations, serious, violations };
}

async function main() {
  const options = parseArgs(process.argv.slice(2));
  const tags = wcagTags();
  console.log(`axe ${axe.version}, rules tagged ${tags.join(' ')}, browser ${options.browser}`);
  const session = await openSession({ browserName: options.browser });
  try {
    const entries = MATRIX.filter((entry) => !options.only || options.only.test(`${entry.label}:${entry.state ?? 'default'}`));
    let cells = 0;
    let failedCells = 0;
    let axeViolations = 0;
    for (const entry of entries) {
      for (const width of options.widths) {
        cells += 1;
        const result = await scanCell(session, entry, width, { shoot: options.shoot });
        axeViolations += result.axe.length;
        const name = `${entry.label}${entry.state ? ` #state=${entry.state}` : ''} @ ${width}`;
        if (result.violations.length === 0) {
          console.log(`ok    ${name}`);
        } else {
          failedCells += 1;
          console.log(`FAIL  ${name}`);
          for (const violation of result.violations) console.log(`        - ${violation}`);
        }
      }
    }
    console.log(`a11y: ${cells} cell(s), ${failedCells} failing, ${axeViolations} axe violation(s) in total`);
    if (options.assert && failedCells > 0) process.exitCode = 1;
  } finally {
    await session.close();
  }
}

if (process.argv[1] && import.meta.url === new URL(`file://${process.argv[1]}`).href) {
  main().catch((error) => {
    console.error(error);
    process.exit(2);
  });
}
