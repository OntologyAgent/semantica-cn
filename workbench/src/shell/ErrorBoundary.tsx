import { Component, type ErrorInfo, type ReactNode } from 'react';
import { withTranslation } from 'react-i18next';

interface Props {
  children: ReactNode;
  t: (key: 'shell.fatalTitle' | 'shell.fatalBody' | 'shell.reload') => string;
}
interface State {
  error: Error | null;
}

/** The shell-level error state instead of a white page. Never shows the key. */
class ErrorBoundaryBase extends Component<Props, State> {
  override state: State = { error: null };

  static getDerivedStateFromError(error: Error): State {
    return { error };
  }

  override componentDidCatch(error: Error, info: ErrorInfo): void {
    // The message only: a thrown value might carry request details.
    console.error('workbench: unhandled render error', error.name, info.componentStack ?? '');
  }

  override render(): ReactNode {
    if (!this.state.error) return this.props.children;
    return (
      <div className="state state--fatal" role="alert">
        <p className="state__title">{this.props.t('shell.fatalTitle')}</p>
        <p className="state__help">{this.props.t('shell.fatalBody')}</p>
        <p className="state__code mono">{this.state.error.name}</p>
        <button type="button" className="btn btn--secondary" onClick={() => window.location.reload()}>
          {this.props.t('shell.reload')}
        </button>
      </div>
    );
  }
}

export const ErrorBoundary = withTranslation()(ErrorBoundaryBase);
