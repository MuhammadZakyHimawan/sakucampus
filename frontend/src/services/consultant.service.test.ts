import { afterEach, describe, expect, it, vi } from 'vitest';
import { askConsultant } from './consultant.service';

interface MockResponseOptions {
  payload?: unknown;
  status?: number;
}

function createResponse({
  payload,
  status = 200,
}: MockResponseOptions = {}): Response {
  return {
    ok: status >= 200 && status < 300,
    status,
    headers: {
      get: (name: string) =>
        name.toLowerCase() === 'content-type' ? 'application/json' : null,
    },
    json: async () => payload,
    text: async () => JSON.stringify(payload),
  } as unknown as Response;
}

afterEach(() => {
  localStorage.clear();
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
});

describe('askConsultant', () => {
  it('returns a clearly labeled demo answer in mock mode', async () => {
    vi.stubEnv('VITE_USE_MOCK_API', 'true');

    const result = await askConsultant('Bagaimana cara menghemat?');

    expect(result.mode).toBe('fallback');
    expect(result.modelName).toBe('mock-demo');
    expect(result.answer).toContain('Mode demo');
  });

  it('posts the message and trimmed history to the backend in live mode', async () => {
    vi.stubEnv('VITE_USE_MOCK_API', 'false');
    const fetchMock = vi.fn().mockResolvedValue(
      createResponse({
        payload: {
          answer: 'Buat anggaran mingguan.',
          mode: 'gemini',
          modelName: 'gemini-3.1-flash-lite',
        },
      }),
    );
    vi.stubGlobal('fetch', fetchMock);

    const result = await askConsultant('  Cara hemat?  ', [
      { role: 'user', content: 'Halo' },
    ]);

    expect(result.answer).toBe('Buat anggaran mingguan.');
    expect(result.mode).toBe('gemini');

    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit];
    expect(url).toContain('/consultant/chat');
    expect(init.method).toBe('POST');
    expect(JSON.parse(init.body as string)).toEqual({
      message: 'Cara hemat?',
      history: [{ role: 'user', content: 'Halo' }],
    });
  });

  it('rejects an empty question', async () => {
    await expect(askConsultant('   ')).rejects.toThrow(
      'Pertanyaan konsultan wajib diisi.',
    );
  });
});
