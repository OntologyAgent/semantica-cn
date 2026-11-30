import { useKeys } from './security/keys';
import { AppShell } from './shell/AppShell';
import { ErrorBoundary } from './shell/ErrorBoundary';
import { KeyGate } from './shell/KeyGate';

/** No key → the key gate; a key → the shell. The boundary keeps a render error from becoming a white page. */
export function App() {
  const { hasKey } = useKeys();
  return <ErrorBoundary>{hasKey ? <AppShell /> : <KeyGate />}</ErrorBoundary>;
}
