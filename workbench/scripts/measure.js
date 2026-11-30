#!/usr/bin/env node
// Measure a page of the REAL application at given widths: viewport, horizontal
// overflow, every focusable element (in the viewport after focus? covered by
// something else?), the size of every `data-m` element.
//
//   node scripts/measure.js <path> [--state <s>] [--widths 1440,1024,768,375] [--assert] [--json]
//
// `--assert` exits 1 when any width overflows horizontally, any focusable
// element is covered or off the viewport, or the screen does not have exactly
// one h1. scripts/a11y-scan.mjs imports `measureCell` for the same checks.
import { openSession } from './support/session.mjs';

export const DEFAULT_WIDTHS = [375, 768, 1024, 1440];

/** Runs inside the page. */
function probe() {
  const viewportWidth = window.innerWidth;
  const viewportHeight = window.innerHeight;
  const describe = (element) => {
    const name = element.getAttribute('aria-label') || element.getAttribute('title') || (element.textContent || '').trim().slice(0, 40);
    return `${element.tagName.toLowerCase()}${element.id ? `#${element.id}` : ''}[${name}]`;
  };
  const visible = (element) => element.getClientRects().length > 0 && getComputedStyle(element).visibility !== 'hidden';
  const focusables = [...document.querySelectorAll('a[href],button,input,select,textarea,[tabindex]')].filter(
    (element) => !element.hasAttribute('disabled') && element.getAttribute('tabindex') !== '-1' && visible(element),
  );
  const offscreen = [];
  const covered = [];
  for (const element of focusables) {
    element.focus();
    const rect = element.getBoundingClientRect();
    const inViewport = rect.top >= 0 && rect.left >= 0 && rect.bottom <= viewportHeight && rect.right <= viewportWidth;
    if (!inViewport) offscreen.push(describe(element));
    const x = Math.min(Math.max(rect.left + rect.width / 2, 0), viewportWidth - 1);
    const y = Math.min(Math.max(rect.top + rect.height / 2, 0), viewportHeight - 1);
    const hit = document.elementFromPoint(x, y);
    if (!(hit === element || element.contains(hit))) covered.push(`${describe(element)} covered by ${hit ? describe(hit) : 'nothing'}`);
  }
  if (focusables[0]) focusables[0].blur();
  window.scrollTo(0, 0); // positions are reported from the top of the document
  const marks = [...document.querySelectorAll('[data-m]')].map((element) => {
    const rect = element.getBoundingClientRect();
    return {
      name: element.dataset.m,
      x: Math.round(rect.left),
      y: Math.round(rect.top + window.scrollY),
      width: Math.round(rect.width),
      height: Math.round(rect.height),
    };
  });
  return {
    viewport: { width: viewportWidth, height: viewportHeight },
    overflow: Math.max(0, document.documentElement.scrollWidth - viewportWidth),
    scrollWidth: document.documentElement.scrollWidth,
    h1: document.querySelectorAll('h1').length,
    focusables: focusables.length,
    offscreen,
    covered,
    marks,
  };
}

/** Measure one cell (page × state × width). Returns the probe result plus `violations`. */
export async function measureCell(session, { path, state = null, width, gate = false }) {
  const { page } = session;
  const consoleBefore = session.errors.length; // only this cell's console errors count
  await page.setViewportSize({ width, height: 900 });
  if (gate) {
    await page.goto(`${session.baseUrl}${path}`);
    await page.waitForSelector('#keygate-key');
    if (state === 'invalid') {
      // The gate's error state: a made-up key, submitted; the server answers 401.
      await page.fill('#keygate-key', `wbk_${'0'.repeat(26)}_${'0'.repeat(43)}`);
      await page.click('button[type=submit]');
      await page.waitForSelector('[role=alert] .keygate__error-title');
    }
  } else {
    await session.goto(path, state);
  }
  // Let the layout settle: media-query listeners, fonts, and every running
  // transition (the navigation bar animates its width for 200ms after a resize —
  // measuring mid-animation would report the width it is leaving behind).
  await page.evaluate(
    () =>
      new Promise((resolve) => {
        const settled = () =>
          document.getAnimations().every((animation) => animation.playState !== 'running');
        const tick = () => (settled() ? resolve() : requestAnimationFrame(tick));
        requestAnimationFrame(tick);
        setTimeout(resolve, 1000); // never wait longer than this
      }),
  );
  const result = await page.evaluate(probe);
  const violations = [];
  if (result.overflow > 0) violations.push(`horizontal overflow of ${result.overflow}px`);
  for (const item of result.covered) violations.push(`focus covered: ${item}`);
  for (const item of result.offscreen) violations.push(`focus off-screen: ${item}`);
  if (result.h1 !== 1) violations.push(`${result.h1} h1 elements (expected exactly 1)`);
  // The browser's own console line for a request the cell meant to fail (the
  // gate's 401 for a made-up key) is the response's status, not a page error.
  const expected = gate && state === 'invalid' ? /401 \(Unauthorized\)/ : null;
  for (const error of session.errors.slice(consoleBefore)) {
    if (expected && expected.test(error)) continue;
    violations.push(`console: ${error}`);
  }
  return { ...result, violations };
}

function parseArgs(argv) {
  const options = { path: '/', state: null, widths: DEFAULT_WIDTHS, assert: false, json: false };
  for (let index = 0; index < argv.length; index += 1) {
    const arg = argv[index];
    if (arg === '--assert') options.assert = true;
    else if (arg === '--json') options.json = true;
    else if (arg === '--state') options.state = argv[++index];
    else if (arg === '--widths') options.widths = argv[++index].split(',').map(Number);
    else if (!arg.startsWith('--')) options.path = arg;
  }
  return options;
}

async function main() {
  const options = parseArgs(process.argv.slice(2));
  const session = await openSession();
  try {
    const rows = [];
    for (const width of options.widths) {
      rows.push(await measureCell(session, { path: options.path, state: options.state, width }));
    }
    if (options.json) {
      console.log(JSON.stringify(rows, null, 2));
    } else {
      for (const row of rows) {
        console.log(
          `${String(row.viewport.width).padStart(4)}×${row.viewport.height}  overflow ${row.overflow}px  scrollWidth ${row.scrollWidth}  h1 ${row.h1}  focusables ${row.focusables}  off-screen ${row.offscreen.length}  covered ${row.covered.length}`,
        );
        for (const mark of row.marks) {
          console.log(`      ${mark.name.padEnd(18)} x ${String(mark.x).padStart(5)}  y ${String(mark.y).padStart(5)}  ${String(mark.width).padStart(5)}×${String(mark.height).padStart(4)}`);
        }
        for (const violation of row.violations) console.log(`      ! ${violation}`);
      }
    }
    const total = rows.reduce((sum, row) => sum + row.violations.length, 0);
    console.log(`measure: ${rows.length} width(s), ${total} violation(s)`);
    if (options.assert && total > 0) process.exitCode = 1;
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
