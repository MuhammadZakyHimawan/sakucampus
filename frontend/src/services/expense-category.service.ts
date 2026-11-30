import { EXPENSE_CATEGORIES } from '@/lib/categories';
import { isMockApiEnabled, STORAGE_KEYS } from '@/lib/config';
import type { ExpenseCategoryItem } from '@/types';
import { apiRequest } from './api-client';
import { createId } from './data-store';
import { readJson, writeJson } from './local-storage';

const MOCK_DELAY = 180;

function wait(milliseconds: number): Promise<void> {
  return new Promise((resolve) => {
    window.setTimeout(resolve, milliseconds);
  });
}

function createBuiltInCategories(): ExpenseCategoryItem[] {
  return EXPENSE_CATEGORIES.map((name) => ({
    id: null,
    name,
    isDefault: true,
  }));
}

function isExpenseCategoryItem(value: unknown): value is ExpenseCategoryItem {
  if (typeof value !== 'object' || value === null) {
    return false;
  }

  const candidate = value as Partial<ExpenseCategoryItem>;

  return (
    (candidate.id === null || typeof candidate.id === 'string') &&
    typeof candidate.name === 'string' &&
    typeof candidate.isDefault === 'boolean'
  );
}

function isExpenseCategoryItemList(
  value: unknown,
): value is ExpenseCategoryItem[] {
  return Array.isArray(value) && value.every(isExpenseCategoryItem);
}

function loadCustomCategories(): ExpenseCategoryItem[] {
  return readJson(
    STORAGE_KEYS.expenseCategories,
    isExpenseCategoryItemList,
    () => [],
  );
}

function saveCustomCategories(items: ExpenseCategoryItem[]): void {
  writeJson(STORAGE_KEYS.expenseCategories, items);
}

export async function getExpenseCategories(): Promise<ExpenseCategoryItem[]> {
  if (!isMockApiEnabled()) {
    return apiRequest<ExpenseCategoryItem[]>('/expense-categories');
  }

  await wait(MOCK_DELAY);

  return [
    ...createBuiltInCategories(),
    ...loadCustomCategories().map((item) => ({ ...item })),
  ];
}

export async function createExpenseCategory(
  name: string,
): Promise<ExpenseCategoryItem> {
  const cleanName = name.trim();

  if (!cleanName) {
    throw new Error('Nama kategori wajib diisi.');
  }

  if (!isMockApiEnabled()) {
    return apiRequest<ExpenseCategoryItem>('/expense-categories', {
      method: 'POST',
      body: { name: cleanName },
    });
  }

  await wait(MOCK_DELAY);

  const customCategories = loadCustomCategories();
  const isDuplicate = [...createBuiltInCategories(), ...customCategories].some(
    (item) => item.name.trim().toLowerCase() === cleanName.toLowerCase(),
  );

  if (isDuplicate) {
    throw new Error('Kategori dengan nama tersebut sudah tersedia.');
  }

  const created: ExpenseCategoryItem = {
    id: createId('cat'),
    name: cleanName,
    isDefault: false,
  };
  saveCustomCategories([...customCategories, created]);

  return { ...created };
}

export async function deleteExpenseCategory(id: string): Promise<void> {
  if (!isMockApiEnabled()) {
    await apiRequest<void>(`/expense-categories/${id}`, { method: 'DELETE' });
    return;
  }

  await wait(MOCK_DELAY);

  const customCategories = loadCustomCategories();
  const exists = customCategories.some((item) => item.id === id);

  if (!exists) {
    throw new Error('Kategori tidak ditemukan.');
  }

  saveCustomCategories(customCategories.filter((item) => item.id !== id));
}
