import { useEffect, useMemo, useState } from 'react';
import { useForm } from 'react-hook-form';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { Textarea } from '@/components/ui/Textarea';
import {
  EXPENSE_CATEGORIES,
  INCOME_CATEGORIES,
  SAVINGS_CATEGORY,
  TRANSACTION_TYPE_LABELS,
} from '@/lib/categories';
import { getExpenseCategories } from '@/services/expense-category.service';
import type { Transaction, TransactionType } from '@/types';
import { toISODate } from '@/utils/date';
import type { TransactionFormValues } from '../schemas';

export interface TransactionFormProps {
  mode: 'create' | 'edit';
  initialTransaction?: Transaction;
  onSubmit: (values: TransactionFormValues) => Promise<void>;
  onCancel: () => void;
}

const TYPE_OPTIONS: TransactionType[] = [
  'expense',
  'income',
  'savings',
  'savings_withdrawal',
  'transfer',
];

export function TransactionForm({
  mode,
  initialTransaction,
  onSubmit,
  onCancel,
}: TransactionFormProps) {
  const [customCategories, setCustomCategories] = useState<string[]>([]);

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    clearErrors,
    setError,
    formState: { errors, isSubmitting },
  } = useForm<TransactionFormValues>({
    defaultValues: {
      description: initialTransaction?.description ?? '',
      amount: initialTransaction?.amount,
      type: initialTransaction?.type ?? 'expense',
      category: initialTransaction?.category ?? '',
      date: initialTransaction?.date.slice(0, 10) ?? toISODate(new Date()),
      note: initialTransaction?.note ?? '',
    } as TransactionFormValues,
  });

  const type = watch('type');

  useEffect(() => {
    let isActive = true;

    void getExpenseCategories()
      .then((items) => {
        if (isActive) {
          setCustomCategories(
            items.map((item) => item.name).filter((name) => name.trim() !== ''),
          );
        }
      })
      .catch(() => undefined);

    return () => {
      isActive = false;
    };
  }, []);

  useEffect(() => {
    if (type === 'savings' || type === 'savings_withdrawal') {
      setValue('category', SAVINGS_CATEGORY);
    } else if (type === 'transfer') {
      setValue('category', 'Lainnya');
    }
  }, [type, setValue]);

  const categoryOptions = useMemo<string[]>(() => {
    if (type === 'income') {
      return [...INCOME_CATEGORIES];
    }

    if (type === 'savings' || type === 'savings_withdrawal') {
      return [SAVINGS_CATEGORY];
    }

    if (type === 'transfer') {
      return ['Lainnya'];
    }

    return Array.from(
      new Set([...(EXPENSE_CATEGORIES as string[]), ...customCategories]),
    );
  }, [customCategories, type]);

  const isCategoryLocked =
    type === 'savings' || type === 'savings_withdrawal' || type === 'transfer';

  const submitForm = handleSubmit(async (values) => {
    clearErrors();
    let isValid = true;

    const description = values.description?.trim() ?? '';
    if (description === '') {
      setError('description', {
        type: 'manual',
        message: 'Deskripsi wajib diisi.',
      });
      isValid = false;
    }

    const amount = Number(values.amount);
    if (!Number.isFinite(amount) || !Number.isInteger(amount) || amount <= 0) {
      setError('amount', {
        type: 'manual',
        message: 'Nominal harus bilangan bulat lebih dari nol.',
      });
      isValid = false;
    }

    if (!/^\d{4}-\d{2}-\d{2}$/.test(values.date ?? '')) {
      setError('date', {
        type: 'manual',
        message: 'Tanggal wajib dipilih.',
      });
      isValid = false;
    }

    if (!categoryOptions.includes(values.category)) {
      setError('category', {
        type: 'manual',
        message: 'Kategori tidak sesuai dengan jenis transaksi.',
      });
      isValid = false;
    }

    if (!isValid) {
      return;
    }

    await onSubmit({
      ...values,
      description,
      amount,
      note: values.note?.trim() ? values.note.trim() : undefined,
    });
  });

  return (
    <form
      onSubmit={submitForm}
      className="flex flex-col gap-4"
      noValidate
    >
      <Input
        label="Deskripsi"
        placeholder="cth. Makan ayam geprek"
        error={errors.description?.message}
        {...register('description')}
      />
      <div className="grid gap-4 sm:grid-cols-2">
        <Input
          label="Nominal (Rp)"
          type="number"
          inputMode="numeric"
          min="0"
          step="1"
          placeholder="cth. 20000"
          hint="Gunakan angka bulat tanpa titik atau koma."
          error={errors.amount?.message}
          {...register('amount', { valueAsNumber: true })}
        />
        <Input
          label="Tanggal"
          type="date"
          error={errors.date?.message}
          {...register('date')}
        />
        <Select
          label="Jenis Transaksi"
          error={errors.type?.message}
          {...register('type')}
        >
          {TYPE_OPTIONS.map((option) => (
            <option key={option} value={option}>
              {TRANSACTION_TYPE_LABELS[option]}
            </option>
          ))}
        </Select>
        <Select
          label="Kategori"
          disabled={isCategoryLocked}
          hint={
            type === 'savings'
              ? 'Kategori otomatis. Saldo berkurang, tabungan bertambah.'
              : type === 'savings_withdrawal'
                ? 'Kategori otomatis. Saldo bertambah, tabungan berkurang.'
                : isCategoryLocked
                  ? 'Kategori ditentukan otomatis sesuai jenis transaksi.'
                  : undefined
          }
          error={errors.category?.message}
          {...register('category')}
        >
          <option value="" disabled>
            Pilih kategori
          </option>
          {categoryOptions.map((category) => (
            <option key={category} value={category}>
              {category}
            </option>
          ))}
        </Select>
        <div className="sm:col-span-2">
          <Textarea
            label="Catatan (opsional)"
            rows={3}
            placeholder="cth. Bareng teman kos"
            error={errors.note?.message}
            {...register('note')}
          />
        </div>
      </div>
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
          {mode === 'edit' ? 'Simpan Perubahan' : 'Tambah Transaksi'}
        </Button>
      </div>
    </form>
  );
}
