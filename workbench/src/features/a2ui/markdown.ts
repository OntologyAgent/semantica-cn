// The Markdown policy for assistant text (contracts/a2ui-catalog.md §渲染安全
// 策略, NFR-004): no raw HTML, no images (alt text only), links rendered as
// non-navigable text with a copy button unless the host is on the allowlist —
// which is empty by default. Everything is then sanitized with an explicit
// allowlist as the second line.
//
// Why not `@a2ui/markdown-it`'s `renderMarkdown`: read from its installed
// source (0.2.4) — it is markdown-it with default rules (images and `<a href>`
// both render) followed by DOMPurify's default profile, and its only option is
// a tag→class map; it cannot express "no images, links not navigable". The
// same two libraries it wraps are used here with the rules overridden.
import createDOMPurify from 'dompurify';
import MarkdownIt from 'markdown-it';

import type { Clipboard } from './clipboard';

/** Hosts that may render as navigable links. Empty: no link is clickable until someone edits this. */
export const LINK_HOST_ALLOWLIST: readonly string[] = Object.freeze([]);

const ALLOWED_TAGS = ['p', 'br', 'strong', 'em', 's', 'code', 'pre', 'ul', 'ol', 'li', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'blockquote', 'hr', 'span', 'button', 'a'];
const ALLOWED_ATTR = ['class', 'href', 'rel', 'target', 'type', 'data-a2ui-copy', 'data-a2ui-href', 'data-a2ui-link'];

export interface MarkdownPolicyOptions {
  copyLabel: string;
  linkHostAllowlist?: readonly string[];
  copy?: Clipboard;
}

export interface MarkdownPolicy {
  /** Markdown → sanitized HTML under the policy. */
  render: (markdown: string) => string;
  copy: Clipboard;
}

function escapeHtml(text: string): string {
  return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

/** A URL is navigable only for an http(s) host on the allowlist; relative and other schemes never are. */
export function hostAllowed(href: string, allowlist: readonly string[]): boolean {
  let url: URL | null = null;
  try {
    url = new URL(href);
  } catch {
    return false;
  }
  return (url.protocol === 'https:' || url.protocol === 'http:') && allowlist.includes(url.hostname);
}

let purifier: ReturnType<typeof createDOMPurify> | null = null;
function sanitize(html: string): string {
  if (!purifier) purifier = createDOMPurify(window);
  return purifier.sanitize(html, {
    ALLOWED_TAGS,
    ALLOWED_ATTR,
    ALLOW_DATA_ATTR: false,
    FORBID_TAGS: ['img', 'style', 'script', 'iframe', 'svg', 'math', 'video', 'audio', 'form', 'input'],
  });
}

export function createMarkdownPolicy(options: MarkdownPolicyOptions): MarkdownPolicy {
  const allowlist = options.linkHostAllowlist ?? LINK_HOST_ALLOWLIST;
  const copy = options.copy ?? ((text: string) => navigator.clipboard.writeText(text));
  const md = new MarkdownIt({ html: false, linkify: false, typographer: false, breaks: true });
  // Images: the alternative text, as text. Nothing is fetched.
  md.renderer.rules.image = (tokens, idx) => escapeHtml(tokens[idx].content || '');
  // Links: a stack, because the close token carries no href of its own.
  const links: { allowed: boolean; href: string }[] = [];
  md.renderer.rules.link_open = (tokens, idx) => {
    const href = tokens[idx].attrGet('href') ?? '';
    const allowed = hostAllowed(href, allowlist);
    links.push({ allowed, href });
    return allowed
      ? `<a href="${escapeHtml(href)}" rel="noopener noreferrer" target="_blank" data-a2ui-link="allowed">`
      : `<span class="a2ui-link" data-a2ui-href="${escapeHtml(href)}">`;
  };
  md.renderer.rules.link_close = () => {
    const link = links.pop() ?? { allowed: false, href: '' };
    return link.allowed
      ? '</a>'
      : `<button type="button" class="a2ui-copy" data-a2ui-copy="${escapeHtml(link.href)}">${escapeHtml(options.copyLabel)}</button></span>`;
  };
  return {
    render: (markdown) => sanitize(md.render(markdown)),
    copy,
  };
}
