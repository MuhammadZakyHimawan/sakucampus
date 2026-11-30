import { useMemo, useState } from 'react';
import { useForm } from 'react-hook-form';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { createExpenseCategory } from '@/services/expense-category.service';
import type { Budget, ExpenseCategoryItem } from '@/types';
import { getMonthRange } from '@/utils/period';
import type { BudgetFormValues } from '../schemas';

export interface BudgetFormProps {
  mode: 'create' | 'edit';
  availableCategories: string[];
  initialBudget?: Budget;
  onCategoryCreated?: (category: ExpenseCategoryItem) => void;
  onSubmit: (values: BudgetFormValues) => Promise<void>;
  onCancel: () => void;
}

export function BudgetForm({
  mode,
  availableCategories,
  initialBudget,
  onCategoryCreated,
  onSubmit,
  onCancel,
}: BudgetFormProps) {
  const monthRange = getMonthRange();
  const [newCategory, setNewCategory] = useState('');
  const [categoryError, setCategoryError] = useState<string | null>(null);
  const [isCreatingCategory, setIsCreatingCategory] = useState(false);
  const [createdCategories, setCreatedCategories] = useState<string[]>([]);

  const {
    register,
    handleSubmit,
    setValue,
    clearErrors,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<BudgetFormValues>({
    defaultValues: {
      category: initialBudget?.category ?? availableCategories[0] ?? '',
      limit: initialBudget?.limit,
      periodStart: initialBudget?.periodStart ?? monthRange.start,
      periodEnd: initialBudget?.periodEnd ?? monthRange.end,
    } as BudgetFormValues,
  });

  const mergedCategories = useMemo(
    () => Array.from(new Set([...availableCategories, ...createdCategories])),
    [availableCategories, createdCategories],
  );

  const isCategoryLocked = mode === 'edit';

  const handleCreateCategory = async () => {
    const name = newCategory.trim();

    if (name === '') {
      setCategoryError('Nama kategori wajib diisi.');
      return;
    }

    if (
      mergedCategories.some(
        (category) => category.toLowerCase() === name.toLowerCase(),
      )
    ) {
      setCategoryError('Kategori dengan nama ini sudah tersedia.');
      return;
    }

    setIsCreatingCategory(true);

    try {
      const created = await createExpenseCategory(name);
      const createdItem: ExpenseCategoryItem =
        typeof created === 'object' &&
        created !== null &&
        'name' in created &&
        typeof created.name === 'string'
          ? (created as ExpenseCategoryItem)
          : { id: null, name, isDefault: false };
      setCreatedCategories((current) => [...current, createdItem.name]);
      onCategoryCreated?.(createdItem);
      setValue('category', createdItem.name, { shouldDirty: true });
      clearErrors('category');
      setCategoryError(null);
      setNewCategory('');
    } catch (createError) {
      setCategoryError(
        createError instanceof Error
          ? createError.message
          : 'Kategori baru gagal dibuat.',
      );
    } finally {
      setIsCreatingCategory(false);
    }
  };

  const submitForm = handleSubmit(async (values) => {
    clearErrors();
    let isValid = true;

    if (!mergedCategories.includes(values.category)) {
      setError('category', {
        type: 'manual',
        message: 'Pilih kategori pengeluaran yang valid.',
      });
      isValid = false;
    }

    const limit = Number(values.limit);
    if (!Number.isFinite(limit) || !Number.isInteger(limit) || limit <= 0) {
      setError('limit', {
        type: 'manual',
        message: 'Batas anggaran harus bilangan bulat lebih dari nol.',
      });
      isValid = false;
    }

    if (!/^\d{4}-\d{2}-\d{2}$/.test(values.periodStart ?? '')) {
      setError('periodStart', {
        type: 'manual',
        message: 'Tanggal mulai wajib dipilih.',
      });
      isValid = false;
    }

    if (!/^\d{4}-\d{2}-\d{2}$/.test(values.periodEnd ?? '')) {
      setError('periodEnd', {
        type: 'manual',
        message: 'Tanggal selesai wajib dipilih.',
      });
      isValid = false;
    } else if (values.periodEnd < values.periodStart) {
      setError('periodEnd', {
        type: 'manual',
        message: 'Tanggal selesai tidak boleh sebelum tanggal mulai.',
      });
      isValid = false;
    }

    if (!isValid) {
      return;
    }

    await onSubmit({ ...values, limit });
  });

  return (
    <form
      onSubmit={submitForm}
      className="flex flex-col gap-4"
      noValidate
    >
      <Select
        label="Kategori Pengeluaran"
        disabled={isCategoryLocked}
        hint={
          isCategoryLocked
            ? 'Kategori tidak dapat diubah saat mengedit anggaran.'
            : 'Pilih kategori bawaan atau kategori tambahan yang sudah dibuat.'
        }
        error={errors.category?.message}
        {...register('category')}
      >
        <option value="" disabled>
          Pilih kategori
        </option>
        {mergedCategories.map((category) => (
          <option key={category} value={category}>
            {category}
          </option>
        ))}
      </Select>
      {!isCategoryLocked ? (
        <div className="flex flex-col gap-2 rounded-lg border border-border bg-background p-3">
          <p className="text-xs font-semibold text-ink">Kategori baru</p>
          <div className="flex flex-col gap-2 sm:flex-row">
            <Input
              className="sm:flex-1"
              placeholder="cth. Langganan aplikasi"
              value={newCategory}
              onChange={(event) => {
                setNewCategory(event.target.value);
                setCategoryError(null);
              }}
              onKeyDown={(event) => {
                if (event.key === 'Enter') {
                  event.preventDefault();
                  void handleCreateCategory();
                }
              }}
              error={categoryError ?? undefined}
              disabled={isCreatingCategory}
              aria-label="Nama kategori baru"
            />
            <Button
              type="button"
              variant="outline"
              onClick={() => void handleCreateCategory()}
              isLoading={isCreatingCategory}
              disabled={newCategory.trim() === ''}
            >
              Tambah
            </Button>
          </div>
        </div>
      ) : null}
      <div className="grid gap-4 sm:grid-cols-2">
        <Input
          label="Batas Anggaran (Rp)"
          type="number"
          inputMode="numeric"
          min="0"
          step="1"
          placeholder="cth. 500000"
          hint="Gunakan angka bulat tanpa titik atau koma."
          error={errors.limit?.message}
          {...register('limit', { valueAsNumber: true })}
        />
        <Input
          label="Periode Mulai"
          type="date"
          error={errors.periodStart?.message}
          {...register('periodStart')}
        />
        <Input
          label="Periode Selesai"
          type="date"
          error={errors.periodEnd?.message}
          {...register('periodEnd')}
        />
      </div>
      <p className="text-xs text-ink-secondary">
        Realisasi anggaran dihitung otomatis dari transaksi pengeluaran pada
        kategori dan periode yang dipilih.
      </p>
      <div className="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
        <Button
          type="button"
          variant="ghost"
          onClick={onCancel}
          disabled={isSubmitting}
        >
          Batal
        </Button>
        <Button type="submit" isLoading={isSubmitting}>
          {mode === 'edit' ? 'Simpan Perubahan' : 'Tambah Anggaran'}
        </Button>
      </div>
    </form>
  );
}
