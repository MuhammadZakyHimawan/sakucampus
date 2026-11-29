import { isMockApiEnabled } from '@/lib/config';
import { DEMO_USER } from '@/mocks/users';
import type {
  ConsultantChatResponse,
  ConsultantTurn,
} from '@/types';
import {
  computeBalance,
  getTotalByType,
  groupExpensesByCategory,
} from '@/utils/calculations';
import { formatCurrency } from '@/utils/currency';
import { apiRequest } from './api-client';
import { loadDataset } from './data-store';

const MOCK_DELAY = 400;

function wait(milliseconds: number): Promise<void> {
  return new Promise((resolve) => {
    window.setTimeout(resolve, milliseconds);
  });
}

function buildMockAnswer(): string {
  const dataset = loadDataset();
  const balance = computeBalance(DEMO_USER.initialBalance, dataset.transactions);
  const expense = getTotalByType(dataset.transactions, 'expense');
  const topCategory = groupExpensesByCategory(dataset.transactions)[0];

  const lines = [
    'Mode demo: Gemini belum terhubung. Ini ringkasan dari data contoh kamu:',
    `Saldo saat ini: ${formatCurrency(balance)}.`,
    `Total pengeluaran: ${formatCurrency(expense)}.`,
  ];
  if (topCategory) {
    lines.push(
      `Kategori pengeluaran terbesar: ${topCategory.category} (${formatCurrency(topCategory.total)}).`,
    );
  }
  lines.push('Aktifkan GEMINI_API_KEY di backend untuk saran personal.');
  return lines.join('\n');
}

export async function askConsultant(
  message: string,
  history: ConsultantTurn[] = [],
): Promise<ConsultantChatResponse> {
  const trimmed = message.trim();
  if (!trimmed) {
    throw new Error('Pertanyaan konsultan wajib diisi.');
  }

  if (!isMockApiEnabled()) {
    return apiRequest<ConsultantChatResponse>('/consultant/chat', {
      method: 'POST',
      body: {
        message: trimmed,
        history: history.slice(-6).map((turn) => ({
          role: turn.role,
          content: turn.content.slice(0, 500),
        })),
      },
    });
  }

  await wait(MOCK_DELAY);

  return {
    answer: buildMockAnswer(),
    mode: 'fallback',
    modelName: 'mock-demo',
  };
}
