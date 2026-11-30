// T026: the Markdown policy — raw HTML as text, no images, links not navigable
// (with copy) unless the host is allowlisted, and nothing the sanitizer does
// not know.
import assert from 'node:assert/strict';
import { test } from 'node:test';


import { LINK_HOST_ALLOWLIST, createMarkdownPolicy, hostAllowed } from '../../src/features/a2ui/markdown';

const policy = () => createMarkdownPolicy({ copyLabel: '复制' });

function html(markdown: string, p = policy()): string {
  return p.render(markdown);
}

function doc(fragment: string): HTMLElement {
  return new DOMParser().parseFromString(`<!doctype html><body>${fragment}</body>`, 'text/html').body;
}

test('a2ui markdown: the default allowlist is empty — no link is navigable anywhere', () => {
  assert.deepEqual([...LINK_HOST_ALLOWLIST], []);
  assert.equal(hostAllowed('https://example.org/x', LINK_HOST_ALLOWLIST), false);
  assert.equal(hostAllowed('/relative/path', ['example.org']), false, 'relative never');
  assert.equal(hostAllowed('javascript:alert(1)', ['example.org']), false, 'other schemes never');
  assert.equal(hostAllowed('https://example.org/x', ['example.org']), true);
  assert.equal(hostAllowed('https://example.org.evil.test/x', ['example.org']), false, 'exact host only');
  assert.equal(hostAllowed('not a url', ['example.org']), false);
});

test('a2ui markdown: raw HTML and <script> appear as text, never as markup', () => {
  const out = html('<script>alert(1)</script> <img src=x onerror=alert(1)> <b>bold?</b>');
  const body = doc(out);
  assert.equal(body.querySelector('script'), null);
  assert.equal(body.querySelector('img'), null);
  assert.equal(body.querySelector('b'), null, 'raw HTML is not interpreted; **bold** is the way');
  assert.match(body.textContent ?? '', /<script>alert\(1\)<\/script>/);
  assert.match(body.textContent ?? '', /<b>bold\?<\/b>/);
});

test('a2ui markdown: an image is its alternative text only — nothing is fetched', () => {
  const out = html('before ![示例图片](https://example.test/pixel.png) after');
  const body = doc(out);
  assert.equal(body.querySelector('img'), null);
  assert.equal(body.innerHTML.includes('pixel.png'), false, 'the URL is not even emitted');
  assert.equal(body.textContent?.trim(), 'before 示例图片 after');
});

test('a2ui markdown: a link is text plus a copy button; it is not an anchor', () => {
  const out = html('see [the spec](https://example.test/spec?x=1&y=2)');
  const body = doc(out);
  assert.equal(body.querySelector('a'), null);
  assert.equal(body.querySelector('[href]'), null);
  const button = body.querySelector('button');
  assert.ok(button);
  assert.equal(button.getAttribute('type'), 'button');
  assert.equal(button.getAttribute('data-a2ui-copy'), 'https://example.test/spec?x=1&y=2');
  assert.equal(button.textContent, '复制');
  assert.equal(body.querySelector('.a2ui-link')?.textContent, 'the spec复制');
});

test('a2ui markdown: an allowlisted host becomes a real link with rel and target; others stay text', () => {
  const p = createMarkdownPolicy({ copyLabel: 'Copy', linkHostAllowlist: ['docs.example.test'] });
  const body = doc(html('[ok](https://docs.example.test/a) and [no](https://other.test/b) and [rel](/local)', p));
  const anchors = body.querySelectorAll('a');
  assert.equal(anchors.length, 1);
  assert.equal(anchors[0].getAttribute('href'), 'https://docs.example.test/a');
  assert.equal(anchors[0].getAttribute('rel'), 'noopener noreferrer');
  assert.equal(anchors[0].getAttribute('target'), '_blank');
  assert.equal(body.querySelectorAll('button').length, 2, 'the other two got a copy button');
});

test('a2ui markdown: bare URLs are not linkified, and markdown structure is kept', () => {
  const body = doc(html('Visit https://example.test now.\n\n- one\n- two\n\n`code` **strong**'));
  assert.equal(body.querySelector('a'), null);
  assert.equal(body.querySelector('ul')?.children.length, 2);
  assert.equal(body.querySelector('code')?.textContent, 'code');
  assert.equal(body.querySelector('strong')?.textContent, 'strong');
});

test('a2ui markdown: the sanitizer strips anything the rules did not produce', () => {
  // Through the same sanitizer the policy uses, with markup the renderer would never emit.
  const p = policy();
  const out = p.render('[x](https://a.test) <svg onload=alert(1)></svg> <iframe src="https://evil.test"></iframe> <style>p{}</style>');
  const body = doc(out);
  for (const tag of ['svg', 'iframe', 'style', 'object', 'embed', 'form', 'input', 'video', 'audio']) {
    assert.equal(body.querySelector(tag), null, tag);
  }
  // What the policy did not produce is either gone or shown as text — never an attribute, never a URL that loads.
  assert.equal(body.querySelector('[onload]'), null);
  assert.equal(body.querySelector('[src]'), null);
  assert.equal(body.innerHTML.includes('<iframe'), false);
});

test('a2ui markdown: an injected clipboard is used by the copy button through the host', async () => {
  const copied: string[] = [];
  const p = createMarkdownPolicy({ copyLabel: '复制', copy: async (text) => void copied.push(text) });
  await p.copy('https://a.test');
  assert.deepEqual(copied, ['https://a.test']);
  assert.equal(doc(html('[x](https://b.test)', p)).querySelector('button')?.textContent, '复制');
});
