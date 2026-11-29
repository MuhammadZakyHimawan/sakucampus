export const APP_NAME = 'SakuCampus';
export const APP_DESCRIPTION =
  'Konsultan keuangan proaktif untuk membantu mahasiswa mengelola uang saku.';

export const DEFAULT_CURRENCY = 'IDR';
export const BUDGET_WARNING_THRESHOLD = 75;
export const BUDGET_EXCEEDED_THRESHOLD = 100;
export const DEFAULT_PAGE_SIZE = 8;

function readMockApiFlag(): boolean {
  const raw = import.meta.env.VITE_USE_MOCK_API;

  if (raw === undefined) {
    return false;
  }

  if (raw === 'true') {
    return true;
  }

  if (raw === 'false') {
    return false;
  }

  throw new Error(
    `Konfigurasi tidak valid: VITE_USE_MOCK_API="${String(raw)}". Gunakan "true" untuk mode mock atau "false" untuk mode live.`,
  );
}

const INITIAL_MOCK_API_ENABLED = readMockApiFlag();

export function isMockApiEnabled(): boolean {
  return readMockApiFlag();
}

export const MOCK_API_ENABLED = INITIAL_MOCK_API_ENABLED;

export const STORAGE_KEYS = {
  token: 'sakucampus.token.v1',
  tokenExpiresAt: 'sakucampus.token-expires-at.v1',
  auth: 'sakucampus.auth.v1',
  profile: 'sakucampus.profile.v1',
  data: 'sakucampus.data.v1',
  preferences: 'sakucampus.preferences.v1',
  goals: 'sakucampus.goals.v1',
  notifications: 'sakucampus.notifications.v1',
  telegram: 'sakucampus.telegram.v1',
} as const;
