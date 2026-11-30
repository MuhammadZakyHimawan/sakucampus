import { afterEach, describe, expect, it, vi } from 'vitest';
import {
  getAiMonitoringLogs,
  getAiMonitoringSummary,
  getSecurityLogs,
  testGemini,
} from './admin-monitoring.service';

function createResponse(payload: unknown): Response {
  return {
    ok: true,
    status: 200,
    headers: {
      get: () => 'application/json',
    },
    json: async () => payload,
  } as unknown as Response;
}

afterEach(() => {
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
});

describe('admin monitoring service', () => {
  it('maps AI filters and omits all selectors', async () => {
    vi.stubEnv('VITE_API_BASE_URL', 'https://api.example.test/v1');
    const fetchMock = vi.fn().mockResolvedValue(createResponse({ items: [], total: 0 }));
    vi.stubGlobal('fetch', fetchMock);

    await getAiMonitoringLogs({
      days: 30,
      source: 'all',
      status: 'all',
      operation: 'all',
      offset: 20,
    });

    const [url] = fetchMock.mock.calls[0] as [string];
    expect(url).toBe(
      'https://api.example.test/v1/admin/ai/monitoring/logs?days=30&limit=50&offset=20',
    );
  });

  it('sends source filter to the AI summary endpoint', async () => {
    vi.stubEnv('VITE_API_BASE_URL', 'https://api.example.test/v1');
    const fetchMock = vi.fn().mockResolvedValue(createResponse({ totalRequests: 1 }));
    vi.stubGlobal('fetch', fetchMock);

    await getAiMonitoringSummary(7, 'gemini');

    const [url] = fetchMock.mock.calls[0] as [string];
    expect(url).toBe(
      'https://api.example.test/v1/admin/ai/monitoring/summary?days=7&source=gemini',
    );
  });

  it('posts prompt to Gemini test endpoint', async () => {
    vi.stubEnv('VITE_API_BASE_URL', 'https://api.example.test/v1');
    const fetchMock = vi.fn().mockResolvedValue(createResponse({ text: 'halo' }));
    vi.stubGlobal('fetch', fetchMock);

    await testGemini('  klasifikasikan transaksi  ');

    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toBe('https://api.example.test/v1/admin/ai/gemini/test');
    expect(init.method).toBe('POST');
    expect(init.body).toBe(JSON.stringify({ prompt: 'klasifikasikan transaksi' }));
  });

  it('maps security filters to query parameters', async () => {
    vi.stubEnv('VITE_API_BASE_URL', 'https://api.example.test/v1');
    const fetchMock = vi.fn().mockResolvedValue(createResponse({ items: [] }));
    vi.stubGlobal('fetch', fetchMock);

    await getSecurityLogs({
      days: 90,
      event: 'login_failed',
      status: 'failure',
      search: ' andi ',
      limit: 20,
    });

    const [url] = fetchMock.mock.calls[0] as [string];
    expect(url).toBe(
      'https://api.example.test/v1/admin/security/logs?days=90&event=login_failed&status=failure&search=andi&limit=20&offset=0',
    );
  });
});
