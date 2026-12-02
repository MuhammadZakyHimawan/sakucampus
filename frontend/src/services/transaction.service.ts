import { INCOME_CATEGORIES, SAVINGS_CATEGORY } from '@/lib/categories';
import { isMockApiEnabled } from '@/lib/config';
import type {
  IncomeCategory,
  PeriodPreset,
  Transaction,
  TransactionInput,
  TransactionSource,
  TransactionType,
} from '@/types';
import { apiRequest } from './api-client';
import { createId, loadDataset, saveDataset } from './data-store';

const MOCK_DELAY = 300;

export interface TransactionQueryParams {
  type?: TransactionType;
  category?: string;
  source?: TransactionSource;
  search?: string;
  startDate?: string;
  endDate?: string;
  preset?: PeriodPreset;
}

function wait(milliseconds: number): Promise<void> {
  return new Promise((resolve) => {
    window.setTimeout(resolve, milliseconds);
  });
}

function isCategoryValidForType(input: TransactionInput): boolean {
  if (input.type === 'expense') {
    return input.category.trim().length > 0;
  }

  if (input.type === 'income') {
    return INCOME_CATEGORIES.includes(input.category as IncomeCategory);
  }

  if (input.type === 'savings' || input.type === 'savings_withdrawal') {
    return input.category.trim() === SAVINGS_CATEGORY;
  }

  return input.category.trim() === 'Lainnya';
}

function validateTransactionInput(input: TransactionInput): void {
  if (!input.description.trim()) {
    throw new Error('Deskripsi transaksi wajib diisi.');
  }

  if (!Number.isInteger(input.amount) || input.amount <= 0) {
    throw new Error('Nominal harus berupa angka bulat lebih besar dari nol.');
  }

  if (!/^\d{4}-\d{2}-\d{2}$/.test(input.date)) {
    throw new Error('Tanggal transaksi tidak valid.');
  }

  if (!isCategoryValidForType(input)) {
    throw new Error('Kategori tidak sesuai dengan jenis transaksi.');
  }
}

export async function getTransactions(
  query?: TransactionQueryParams,
): Promise<Transaction[]> {
  if (!isMockApiEnabled()) {
    return apiRequest<Transaction[]>('/transactions', {
      params: query
        ? {
            type: query.type,
            category: query.category,
            source: query.source,
            search: query.search,
            start_date: query.startDate,
            end_date: query.endDate,
            preset: query.preset,
          }
        : undefined,
    });
  }

  await wait(MOCK_DELAY);

  return loadDataset().transactions;
}

export async function createTransaction(
  input: TransactionInput,
): Promise<Transaction> {
  validateTransactionInput(input);

  if (!isMockApiEnabled()) {
    return apiRequest<Transaction>('/transactions', {
      method: 'POST',
      body: {
        description: input.description.trim(),
        amount: input.amount,
        type: input.type,
        category: input.category.trim(),
        date: input.date,
        note: input.note?.trim() ? input.note.trim() : null,
      },
    });
  }

  await wait(MOCK_DELAY);

  const dataset = loadDataset();
  const transaction: Transaction = {
    id: createId('trx'),
    description: input.description.trim(),
    amount: input.amount,
    type: input.type,
    category: input.category.trim(),
    date: input.date,
    source: 'manual',
    note: input.note?.trim() ? input.note.trim() : undefined,
  };
  const transactions = [transaction, ...dataset.transactions];

  saveDataset({ ...dataset, transactions });

  return transaction;
}

export async function updateTransaction(
  id: string,
  input: TransactionInput,
): Promise<Transaction> {
  validateTransactionInput(input);

  if (!isMockApiEnabled()) {
    return apiRequest<Transaction>(`/transactions/${id}`, {
      method: 'PATCH',
      body: {
        description: input.description.trim(),
        amount: input.amount,
        type: input.type,
        category: input.category.trim(),
        date: input.date,
        note: input.note?.trim() ? input.note.trim() : null,
      },
    });
  }

  await wait(MOCK_DELAY);

  const dataset = loadDataset();
  const index = dataset.transactions.findIndex(
    (transaction) => transaction.id === id,
  );

  if (index === -1) {
    throw new Error('Transaksi tidak ditemukan.');
  }

  const updated: Transaction = {
    ...dataset.transactions[index],
    ...input,
    description: input.description.trim(),
    category: input.category.trim(),
    note: input.note?.trim() ? input.note.trim() : undefined,
  };
  const transactions = [...dataset.transactions];
  transactions[index] = updated;

  saveDataset({ ...dataset, transactions });

  return updated;
}

export async function deleteTransaction(id: string): Promise<void> {
  if (!isMockApiEnabled()) {
    await apiRequest<void>(`/transactions/${id}`, { method: 'DELETE' });
    return;
  }

  await wait(MOCK_DELAY);

  const dataset = loadDataset();
  const transactions = dataset.transactions.filter(
    (transaction) => transaction.id !== id,
  );

  if (transactions.length === dataset.transactions.length) {
    throw new Error('Transaksi tidak ditemukan.');
  }

  saveDataset({ ...dataset, transactions });
}
