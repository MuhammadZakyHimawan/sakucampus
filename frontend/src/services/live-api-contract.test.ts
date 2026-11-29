import { STORAGE_KEYS, isMockApiEnabled } from '@/lib/config';
import type { User } from '@/types';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { getAccessToken, setAccessToken, setOnUnauthorizedHandler } from './api-client';
import {
  fetchCurrentUser,
  getStoredUser,
  login,
  logout,
} from './auth.service';
import {
  createBudget,
  getBudgets,
} from './budget.service';
import { getEducationArticles } from './education.service';
import { getGoals } from './goals.service';
import { getNotifications } from './notifications.service';
import { fetchFinanceSettings } from './settings.service';
import { connectTelegram } from './telegram.service';
import {
  createTransaction,
  deleteTransaction,
  getTransactions,
  updateTransaction,
} from './transaction.service';
import { downloadReportPdf } from './analytics.service';

const BASE_URL = 'https://api.test/v1';

const user: User = {
  id: 'user-live-1',
  name: 'Mahasiswa Live',
  email: 'mahasiswa@example.com',
  currency: 'IDR',
  initialBalance: 500_000,
  minBalance: 100_000,
};

interface JsonResponseOptions {
  payload?: unknown;
  status?: number;
}

function jsonResponse({
  payload,
  status = 200,
}: JsonResponseOptions = {}): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    headers: {
      get: (name: string) =>
        name.toLowerCase() === 'content-type' ? 'application/json' : null,
    },
    json: async () => payload,
    text: async () => (typeof payload === 'string' ? payload : JSON.stringify(payload)),
  } as unknown as Response;
}

function noContentResponse(): Response {
  return {
    ok: true,
    status: 204,
    headers: { get: () => null },
    json: async () => undefined,
    text: async () => '',
  } as unknown as Response;
}

function pdfResponse(filename: string): Response {
  return {
    ok: true,
    status: 200,
    headers: {
      get: (name: string) => {
        if (name.toLowerCase() === 'content-disposition') {
          return `attachment; filename="${filename}"`;
        }
        return 'application/pdf';
      },
    },
    blob: async () => new Blob(['%PDF-1.4 live'], { type: 'application/pdf' }),
    json: async () => undefined,
    text: async () => '',
  } as unknown as Response;
}

function callAt(fetchMock: ReturnType<typeof vi.fn>, index: number) {
  return fetchMock.mock.calls[index] as [string, RequestInit];
}

function headersOf(init: RequestInit): Headers {
  return init.headers as Headers;
}

beforeEach(() => {
  vi.stubEnv('VITE_USE_MOCK_API', 'false');
  vi.stubEnv('VITE_API_BASE_URL', BASE_URL);
});

afterEach(() => {
  setOnUnauthorizedHandler(null);
  setAccessToken(null);
  window.localStorage.clear();
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe('live API configuration', () => {
  it('reads the mock flag dynamically and rejects invalid values at module load', async () => {
    vi.stubEnv('VITE_USE_MOCK_API', 'true');
    expect(isMockApiEnabled()).toBe(true);

    vi.stubEnv('VITE_USE_MOCK_API', 'false');
    expect(isMockApiEnabled()).toBe(false);

    vi.stubEnv('VITE_USE_MOCK_API', 'sometimes');
    const configPath = '../lib/config?invalid-flag';
    await expect(import(configPath)).rejects.toThrow(/VITE_USE_MOCK_API/);
  });
});

describe('live auth contract', () => {
  it('logs in, fetches the current user, and logs out with Bearer headers', async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(
        jsonResponse({
          payload: {
            accessToken: 'live-token',
            tokenType: 'Bearer',
            expiresIn: 3600,
            user,
          },
        }),
      )
      .mockResolvedValueOnce(jsonResponse({ payload: user }))
      .mockResolvedValueOnce(jsonResponse({ payload: { ok: true } }));
    vi.stubGlobal('fetch', fetchMock);

    await expect(login('  MAHASISWA@EXAMPLE.COM ', 'secret')).resolves.toEqual(
      user,
    );
    expect(window.localStorage.getItem(STORAGE_KEYS.token)).toBe('live-token');
    expect(
      Number(window.localStorage.getItem(STORAGE_KEYS.tokenExpiresAt)),
    ).toBeGreaterThan(Date.now());

    const [loginUrl, loginInit] = callAt(fetchMock, 0);
    expect(loginUrl).toBe(`${BASE_URL}/auth/login`);
    expect(loginInit.method).toBe('POST');
    expect(JSON.parse(loginInit.body as string)).toEqual({
      email: 'mahasiswa@example.com',
      password: 'secret',
    });
    expect(headersOf(loginInit).has('Authorization')).toBe(false);

    await expect(fetchCurrentUser()).resolves.toEqual(user);
    const [meUrl, meInit] = callAt(fetchMock, 1);
    expect(meUrl).toBe(`${BASE_URL}/auth/me`);
    expect(headersOf(meInit).get('Authorization')).toBe('Bearer live-token');

    logout();
    await vi.waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(3));

    const [logoutUrl, logoutInit] = callAt(fetchMock, 2);
    expect(logoutUrl).toBe(`${BASE_URL}/auth/logout`);
    expect(logoutInit.method).toBe('POST');
    expect(headersOf(logoutInit).get('Authorization')).toBe('Bearer live-token');
    expect(getAccessToken()).toBeNull();
    expect(getStoredUser()).toBeNull();
  });

  it('uses expiresIn to expire a stored session without a refresh flow', () => {
    setAccessToken('expired-token', -1);
    window.localStorage.setItem(STORAGE_KEYS.auth, JSON.stringify(user));

    expect(getStoredUser()).toBeNull();
    expect(getAccessToken()).toBeNull();
    expect(window.localStorage.getItem(STORAGE_KEYS.auth)).toBeNull();
  });
});

describe('live transaction contract', () => {
  const transactionInput = {
    description: '  Kopi susu  ',
    amount: 36_000,
    type: 'expense' as const,
    category: 'Gaya Hidup' as const,
    date: '2026-11-28',
    source: 'manual' as const,
    note: '  catatan  ',
  };

  it('sends camelCase payloads and accepts a 204 delete', async () => {
    const created = { id: 'trx-1', ...transactionInput };
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(jsonResponse({ payload: [created] }))
      .mockResolvedValueOnce(jsonResponse({ payload: created }))
      .mockResolvedValueOnce(jsonResponse({ payload: created }))
      .mockResolvedValueOnce(noContentResponse());
    vi.stubGlobal('fetch', fetchMock);
    setAccessToken('transactions-token');

    await expect(
      getTransactions({
        type: 'expense',
        search: 'kopi',
        startDate: '2026-11-01',
      }),
    ).resolves.toEqual([created]);
    const [listUrl, listInit] = callAt(fetchMock, 0);
    expect(listUrl).toBe(
      `${BASE_URL}/transactions?type=expense&search=kopi&start_date=2026-11-01`,
    );
    expect(headersOf(listInit).get('Authorization')).toBe(
      'Bearer transactions-token',
    );

    await expect(createTransaction(transactionInput)).resolves.toEqual(created);
    const [createUrl, createInit] = callAt(fetchMock, 1);
    expect(createUrl).toBe(`${BASE_URL}/transactions`);
    expect(createInit.method).toBe('POST');
    expect(JSON.parse(createInit.body as string)).toEqual({
      description: 'Kopi susu',
      amount: 36_000,
      type: 'expense',
      category: 'Gaya Hidup',
      date: '2026-11-28',
      source: 'manual',
      note: 'catatan',
    });

    await expect(updateTransaction('trx-1', transactionInput)).resolves.toEqual(
      created,
    );
    const [updateUrl, updateInit] = callAt(fetchMock, 2);
    expect(updateUrl).toBe(`${BASE_URL}/transactions/trx-1`);
    expect(updateInit.method).toBe('PATCH');
    expect(JSON.parse(updateInit.body as string)).not.toHaveProperty(
      'startDate',
    );

    await expect(deleteTransaction('trx-1')).resolves.toBeUndefined();
    const [deleteUrl, deleteInit] = callAt(fetchMock, 3);
    expect(deleteUrl).toBe(`${BASE_URL}/transactions/trx-1`);
    expect(deleteInit.method).toBe('DELETE');
    expect(deleteInit.body).toBeUndefined();
  });

  it('clears the session and calls the central handler on a background 401', async () => {
    setAccessToken('expired-token');
    window.localStorage.setItem(STORAGE_KEYS.auth, JSON.stringify(user));
    const onUnauthorized = vi.fn();
    setOnUnauthorizedHandler(onUnauthorized);
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        jsonResponse({ status: 401, payload: { detail: 'Token kedaluwarsa' } }),
      ),
    );

    await expect(getTransactions()).rejects.toMatchObject({
      status: 401,
      message: 'Token kedaluwarsa',
    });

    expect(getAccessToken()).toBeNull();
    expect(window.localStorage.getItem(STORAGE_KEYS.auth)).toBeNull();
    expect(
      window.localStorage.getItem(STORAGE_KEYS.tokenExpiresAt),
    ).toBeNull();
    expect(onUnauthorized).toHaveBeenCalledTimes(1);
  });
});

describe('live domain service branches', () => {
  it('uses live endpoints for budgets, goals, notifications, and settings', async () => {
    const budget = {
      id: 'budget-1',
      category: 'Kebutuhan Primer' as const,
      limit: 1_000_000,
      periodStart: '2026-11-01',
      periodEnd: '2026-11-30',
    };
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(jsonResponse({ payload: [budget] }))
      .mockResolvedValueOnce(jsonResponse({ payload: budget }))
      .mockResolvedValueOnce(
        jsonResponse({
          payload: [
            {
              id: 'goal-1',
              name: 'Dana Darurat',
              targetAmount: 5_000_000,
              savedAmount: 1_000_000,
              deadline: '2026-12-31',
            },
          ],
        }),
      )
      .mockResolvedValueOnce(
        jsonResponse({
          payload: [
            {
              id: 'notif-1',
              type: 'info',
              title: 'Info',
              message: 'Pesan',
              date: '2026-11-28',
              read: false,
            },
          ],
        }),
      )
      .mockResolvedValueOnce(
        jsonResponse({
          payload: {
            initialBalance: 500_000,
            minBalance: 100_000,
            currency: 'IDR',
            period: '30d',
            notifyBudget: true,
            notifyBalance: true,
            notifyGoal: true,
          },
        }),
      );
    vi.stubGlobal('fetch', fetchMock);
    setAccessToken('domain-token');

    await expect(getBudgets()).resolves.toEqual([budget]);
    expect(callAt(fetchMock, 0)[0]).toBe(`${BASE_URL}/budgets`);

    await expect(createBudget(budget)).resolves.toEqual(budget);
    const [createBudgetUrl, createBudgetInit] = callAt(fetchMock, 1);
    expect(createBudgetUrl).toBe(`${BASE_URL}/budgets`);
    expect(createBudgetInit.method).toBe('POST');

    await expect(getGoals()).resolves.toHaveLength(1);
    expect(callAt(fetchMock, 2)[0]).toBe(`${BASE_URL}/goals`);

    await expect(getNotifications(true)).resolves.toHaveLength(1);
    expect(callAt(fetchMock, 3)[0]).toBe(
      `${BASE_URL}/notifications?unread_only=true`,
    );

    await expect(fetchFinanceSettings()).resolves.toMatchObject({
      currency: 'IDR',
      period: '30d',
    });
    expect(callAt(fetchMock, 4)[0]).toBe(`${BASE_URL}/settings/finance`);
    expect(
      headersOf(callAt(fetchMock, 4)[1]).get('Authorization'),
    ).toBe('Bearer domain-token');
  });

  it('blocks mock-only education and Telegram connect helpers in live mode', async () => {
    await expect(getEducationArticles()).rejects.toThrow(/backend/);
    await expect(connectTelegram('mahasiswa')).rejects.toThrow(/mode mock/);
  });
});

describe('live PDF contract', () => {
  it('downloads a PDF blob with the server-provided filename', async () => {
    class URLWithObjectUrls extends URL {
      static createObjectURL = vi.fn(() => 'blob:report');
      static revokeObjectURL = vi.fn();
    }
    vi.stubGlobal('URL', URLWithObjectUrls);

    const filename = 'SakuCampus_Laporan_2026-11.pdf';
    const fetchMock = vi
      .fn()
      .mockResolvedValue(pdfResponse(filename));
    vi.stubGlobal('fetch', fetchMock);
    setAccessToken('pdf-token');
    const clickSpy = vi
      .spyOn(HTMLAnchorElement.prototype, 'click')
      .mockImplementation(function (this: HTMLAnchorElement) {
        expect(this.download).toBe(filename);
      });

    await expect(downloadReportPdf({ preset: 'month' })).resolves.toBe(filename);

    const [url, init] = callAt(fetchMock, 0);
    expect(url).toBe(`${BASE_URL}/reports/pdf?preset=month`);
    expect(headersOf(init).get('Authorization')).toBe('Bearer pdf-token');
    expect(clickSpy).toHaveBeenCalledTimes(1);
    expect(URLWithObjectUrls.createObjectURL).toHaveBeenCalledTimes(1);
  });
});
