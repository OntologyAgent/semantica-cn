// Line icons drawn with SVG paths: no emoji, no Unicode characters as icons.
// Every icon is decorative (`aria-hidden`); the control around it carries the name.
import type { SVGProps } from 'react';

function Icon(props: SVGProps<SVGSVGElement> & { children: import('react').ReactNode }) {
  const { children, ...rest } = props;
  return (
    <svg
      viewBox="0 0 24 24"
      width="20"
      height="20"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.75"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
      {...rest}
    >
      {children}
    </svg>
  );
}

export const OverviewIcon = () => (
  <Icon>
    <rect x="3" y="3" width="7" height="7" rx="1.5" />
    <rect x="14" y="3" width="7" height="7" rx="1.5" />
    <rect x="3" y="14" width="7" height="7" rx="1.5" />
    <rect x="14" y="14" width="7" height="7" rx="1.5" />
  </Icon>
);
export const ProjectsIcon = () => (
  <Icon>
    <path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" />
  </Icon>
);
export const OntologyIcon = () => (
  <Icon>
    <circle cx="12" cy="5" r="2.5" />
    <circle cx="5" cy="18" r="2.5" />
    <circle cx="19" cy="18" r="2.5" />
    <path d="M10.5 7 6 15.5M13.5 7l4.5 8.5" />
  </Icon>
);
export const QualityIcon = () => (
  <Icon>
    <path d="M4 12.5 9 17.5 20 6.5" />
  </Icon>
);
export const VersionsIcon = () => (
  <Icon>
    <path d="M12 3v18M5 8l7-5 7 5M5 16l7 5 7-5" />
  </Icon>
);
export const ConsoleIcon = () => (
  <Icon>
    <path d="M4 5h16v14H4z" />
    <path d="M7 9l3 3-3 3M12 15h5" />
  </Icon>
);
export const GovernanceIcon = () => (
  <Icon>
    <path d="M12 3 4 6v6c0 4.5 3.5 7.5 8 9 4.5-1.5 8-4.5 8-9V6z" />
    <path d="M9 12l2 2 4-4" />
  </Icon>
);
export const KeyIcon = () => (
  <Icon>
    <circle cx="8" cy="12" r="4" />
    <path d="M12 12h9M18 12v3M21 12v2" />
  </Icon>
);
export const GlobeIcon = () => (
  <Icon>
    <circle cx="12" cy="12" r="9" />
    <path d="M3 12h18M12 3c3 3.5 3 14.5 0 18M12 3c-3 3.5-3 14.5 0 18" />
  </Icon>
);
export const MenuIcon = () => (
  <Icon>
    <path d="M4 7h16M4 12h16M4 17h16" />
  </Icon>
);
export const ChevronIcon = () => (
  <Icon width="16" height="16">
    <path d="M9 6l6 6-6 6" />
  </Icon>
);
