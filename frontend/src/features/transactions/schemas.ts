import { z } from 'zod';
import { INCOME_CATEGORIES, SAVINGS_CATEGORY } from '@/lib/categories';

export const transactionSchema = z
  .object({
    description: z
      .string()
      .trim()
      .min(1, 'Deskripsi wajib diisi.')
      .max(120, 'Deskripsi maksimal 120 karakter.'),
    amount: z.preprocess(
      (value) => (value === '' || value === null ? undefined : value),
      z.coerce
        .number({ invalid_type_error: 'Nominal wajib diisi.' })
        .int('Nominal harus bilangan bulat tanpa desimal.')
        .positive('Nominal harus lebih besar dari nol.'),
    ),
    type: z.enum(
      ['income', 'expense', 'transfer', 'savings', 'savings_withdrawal'],
      {
        errorMap: () => ({ message: 'Jenis transaksi wajib dipilih.' }),
      },
    ),
    category: z.string().min(1, 'Kategori wajib dipilih.'),
    date: z
      .string()
      .regex(/^\d{4}-\d{2}-\d{2}$/, 'Tanggal wajib dipilih.'),
    note: z.string().trim().max(200, 'Catatan maksimal 200 karakter.').optional(),
  })
  .superRefine((values, context) => {
    const isValid =
      (values.type === 'expense' && values.category.trim().length > 0) ||
      (values.type === 'income' &&
        (INCOME_CATEGORIES as string[]).includes(values.category)) ||
      (values.type === 'savings' && values.category === SAVINGS_CATEGORY) ||
      (values.type === 'savings_withdrawal' &&
        values.category === SAVINGS_CATEGORY) ||
      (values.type === 'transfer' && values.category === 'Lainnya');

    if (!isValid) {
      context.addIssue({
        code: z.ZodIssueCode.custom,
        path: ['category'],
        message: 'Kategori tidak sesuai dengan jenis transaksi.',
      });
    }
  });

export type TransactionFormValues = z.infer<typeof transactionSchema>;
