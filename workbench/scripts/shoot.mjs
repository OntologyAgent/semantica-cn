#!/usr/bin/env node
// Behind scripts/shoot.py: screenshots of a page of the REAL application at the
// requested widths, after pasting a key (which a plain headless-Chrome command
// line cannot do). Widths under 500px use Playwright's real viewport.
//
//   node scripts/shoot.mjs --name shell --path / [--state <s>] [--widths 1440,768,390]
//
// Output: screenshots/<name>-<width>.png (not committed).
import { mkdirSync } from 'node:fs';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

import { openSession } from './support/session.mjs';

const here = fileURLToPath(new URL('.', import.meta.url));

function parseArgs(argv) {
  const options = { name: 'shell', path: '/', state: null, widths: [1440, 768, 390] };
  for (let index = 0; index < argv.length; index += 1) {
    const arg = argv[index];
    if (arg === '--name') options.name = argv[++index];
    else if (arg === '--path') options.path = argv[++index];
    else if (arg === '--state') options.state = argv[++index];
    else if (arg === '--widths') options.widths = argv[++index].split(',').map(Number);
  }
  return options;
}

async function main() {
  const options = parseArgs(process.argv.slice(2));
  const dir = resolve(here, '../screenshots');
  mkdirSync(dir, { recursive: true });
  const session = await openSession();
  try {
    for (const width of options.widths) {
      await session.page.setViewportSize({ width, height: width < 500 ? 844 : 900 });
      await session.goto(options.path, options.state);
      // The loading ladder shows nothing under 300ms; give the page its settled state.
      await session.page.waitForTimeout(350);
      const file = resolve(dir, `${options.name}-${width}.png`);
      await session.page.screenshot({ path: file, fullPage: true });
      const overflow = await session.page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      console.log(`${file}  (${width}px${overflow > 0 ? `, horizontal overflow ${overflow}px` : ', no horizontal overflow'})`);
    }
    for (const error of session.errors) console.log(`console: ${error}`);
    if (session.errors.length > 0) process.exitCode = 1;
  } finally {
    await session.close();
  }
}

main().catch((error) => {
  console.error(error);
  process.exit(2);
});
