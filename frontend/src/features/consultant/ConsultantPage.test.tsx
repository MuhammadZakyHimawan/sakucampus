import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ConsultantPage } from './ConsultantPage';
import { askConsultant } from '@/services/consultant.service';

vi.mock('@/services/consultant.service', () => ({
  askConsultant: vi.fn(),
}));

const askConsultantMock = vi.mocked(askConsultant);

afterEach(() => {
  vi.clearAllMocks();
});

describe('ConsultantPage', () => {
  it('sends a question and renders the consultant answer', async () => {
    askConsultantMock.mockResolvedValue({
      answer: 'Coba batasi pengeluaran kopi bulan ini.',
      mode: 'fallback',
      modelName: 'mock-demo',
    });

    const user = userEvent.setup();
    render(<ConsultantPage />);

    await user.type(
      screen.getByLabelText('Pertanyaanmu'),
      'Bagaimana cara menghemat?',
    );
    await user.click(screen.getByRole('button', { name: /Kirim/i }));

    expect(
      await screen.findByText('Coba batasi pengeluaran kopi bulan ini.'),
    ).toBeTruthy();
    expect(askConsultantMock).toHaveBeenCalledWith('Bagaimana cara menghemat?', []);
  });
});
