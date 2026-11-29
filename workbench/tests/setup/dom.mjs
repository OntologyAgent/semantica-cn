// DOM bootstrap for the unit tests, loaded with `--import` before Node opens
// the test files (the same jsdom setup Explorer's tests inline, shared here).
// Sets a window, a document and a controllable `matchMedia`; the test files
// import React and testing-library afterwards.
import { JSDOM } from 'jsdom';

const dom = new JSDOM('<!doctype html><html lang=""><body><div id="root"></div></body></html>', {
  url: 'http://localhost/',
  pretendToBeVisual: true,
});

const media = new Map(); // query → matches
const mediaListeners = new Map(); // query → Set<listener>

/** jsdom has no matchMedia; tests drive it through `setMediaQuery` below. */
dom.window.matchMedia = (query) => ({
  matches: media.get(query) ?? false,
  media: query,
  onchange: null,
  addEventListener(type, listener) {
    if (type !== 'change') return;
    if (!mediaListeners.has(query)) mediaListeners.set(query, new Set());
    mediaListeners.get(query).add(listener);
  },
  removeEventListener(type, listener) {
    if (type === 'change') mediaListeners.get(query)?.delete(listener);
  },
  addListener() {},
  removeListener() {},
  dispatchEvent() {
    return false;
  },
});

Object.assign(globalThis, {
  window: dom.window,
  document: dom.window.document,
  HTMLElement: dom.window.HTMLElement,
  HTMLInputElement: dom.window.HTMLInputElement,
  HTMLAnchorElement: dom.window.HTMLAnchorElement,
  HTMLButtonElement: dom.window.HTMLButtonElement,
  Node: dom.window.Node,
  Event: dom.window.Event,
  CustomEvent: dom.window.CustomEvent,
  PopStateEvent: dom.window.PopStateEvent, // the router's navigate() dispatches one
  HashChangeEvent: dom.window.HashChangeEvent,
  MouseEvent: dom.window.MouseEvent,
  KeyboardEvent: dom.window.KeyboardEvent,
  Element: dom.window.Element,
  SVGElement: dom.window.SVGElement,
  MutationObserver: dom.window.MutationObserver,
  getComputedStyle: dom.window.getComputedStyle.bind(dom.window),
  requestAnimationFrame: dom.window.requestAnimationFrame.bind(dom.window),
  cancelAnimationFrame: dom.window.cancelAnimationFrame.bind(dom.window),
  IS_REACT_ACT_ENVIRONMENT: true, // testing-library drives renders through React's act()
});
Object.defineProperty(globalThis, 'navigator', {
  configurable: true,
  value: dom.window.navigator,
});

/** test helper backing `tests/setup/media.ts` */
globalThis.__workbenchMedia = {
  set(query, matches) {
    media.set(query, matches);
    for (const listener of mediaListeners.get(query) ?? []) listener({ matches, media: query });
  },
};
