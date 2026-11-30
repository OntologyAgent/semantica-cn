// `copyText`'s default clipboard. Injected everywhere else so tests never
// touch the system clipboard. Returns whether the copy happened.
export type Clipboard = (text: string) => Promise<void>;

export async function copyText(text: string, clipboard: Clipboard = navigator.clipboard.writeText.bind(navigator.clipboard)): Promise<boolean> {
  try {
    await clipboard(text);
    return true;
  } catch {
    return false;
  }
}
