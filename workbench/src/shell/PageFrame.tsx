import type { ReactNode } from 'react';

/** One noun `h1` per screen; to its right only real actions and a freshness stamp. */
export function PageFrame({
  title,
  intro,
  actions,
  stamp,
  children,
}: {
  title: string;
  intro?: string;
  actions?: ReactNode;
  stamp?: ReactNode;
  children?: ReactNode;
}) {
  return (
    <article className="page">
      <header className="page__head">
        <h1 className="page__title" data-m="h1">
          {title}
        </h1>
        {(actions || stamp) && (
          <div className="page__meta">
            {stamp}
            {actions}
          </div>
        )}
      </header>
      {intro && <p className="page__intro">{intro}</p>}
      {children}
    </article>
  );
}
