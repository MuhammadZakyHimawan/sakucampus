import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { askConsultant } from '@/services/consultant.service';
import { ChatWidget } from './ChatWidget';

vi.mock('@/services/consultant.service', () => ({
  askConsultant: vi.fn(),
}));

const askConsultantMock = vi.mocked(askConsultant);

function renderWidget(path = '/dashboard') {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <ChatWidget />
    </MemoryRouter>,
  );
}

afterEach(() => {
  vi.clearAllMocks();
});

describe('ChatWidget', () => {
  it('opens the panel and sends a question', async () => {
    askConsultantMock.mockResolvedValue({
      answer: 'Coba batasi jajan minggu ini.',
      mode: 'fallback',
      modelName: 'mock-demo',
    });

    const user = userEvent.setup();
    renderWidget();

    expect(screen.getByRole('button', { name: /Buka konsultan/i })).toBeTruthy();
    await user.click(screen.getByRole('button', { name: /Buka konsultan/i }));

    expect(screen.getByRole('region', { name: 'Obrolan konsultan' })).toBeTruthy();
    await user.type(screen.getByLabelText('Pertanyaanmu'), 'Cara hemat?');
    await user.click(screen.getByRole('button', { name: /Kirim pertanyaan/i }));

    expect(
      await screen.findByText('Coba batasi jajan minggu ini.'),
    ).toBeTruthy();
    expect(askConsultantMock).toHaveBeenCalledWith('Cara hemat?', []);
  });

  it('submits with Enter and closes with Escape', async () => {
    askConsultantMock.mockResolvedValue({
      answer: 'Catat pengeluaran harianmu.',
      mode: 'gemini',
      modelName: 'gemini-3.1-flash-lite',
    });

    const user = userEvent.setup();
    renderWidget();
    await user.click(screen.getByRole('button', { name: /Buka konsultan/i }));

    await user.type(screen.getByLabelText('Pertanyaanmu'), 'Apa saranmu?{Enter}');
    expect(await screen.findByText('Catat pengeluaran harianmu.')).toBeTruthy();

    await user.keyboard('{Escape}');
    expect(screen.queryByLabelText('Pertanyaanmu')).toBeNull();
  });

  it('is hidden on the full consultant page', () => {
    renderWidget('/consultant');

    expect(screen.queryByRole('button', { name: /Buka konsultan/i })).toBeNull();
  });
});
