// How an identity is named on screen. The three preset identities (建模者 /
// 评审者 / 发布者) are product copy, not a person's name, so they follow the
// interface language; any other identity keeps exactly the name it was given
// in identities.yaml. The server returns the stored name; the mapping is by
// that name in either language, so switching back and forth is stable.
import { useTranslation } from 'react-i18next';

type Preset = 'modeler' | 'reviewer' | 'publisher';

const PRESET_BY_NAME: Record<string, Preset> = {
  建模者: 'modeler',
  Modeler: 'modeler',
  评审者: 'reviewer',
  Reviewer: 'reviewer',
  发布者: 'publisher',
  Publisher: 'publisher',
};

/** Hook form: re-renders on a language switch. */
export function useIdentityName(displayName: string): string {
  const { t } = useTranslation();
  return identityName(displayName, (preset) => t(`identity.names.${preset}`));
}

/** Which preset an identity's stored name belongs to, or null for any other name. */
export function presetKeyOf(displayName: string): Preset | null {
  return PRESET_BY_NAME[displayName] ?? null;
}

function identityName(displayName: string, label: (preset: Preset) => string): string {
  const preset = presetKeyOf(displayName);
  return preset ? label(preset) : displayName;
}
