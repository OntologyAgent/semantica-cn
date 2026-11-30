import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';

import './i18n'; // inlined resources; init is synchronous, so the first render is in the right language
import './styles/tokens.css';
import './styles/base.css';
import './styles/a2ui-tokens.css';
import './shell/shell.css';
import './dev/dev.css';
import { App } from './App';

const root = document.getElementById('root');
if (!root) throw new Error('missing #root');

createRoot(root).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
