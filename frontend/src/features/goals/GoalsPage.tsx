import { useState } from 'react';
import { zodResolver } from '@hookform/resolvers/zod';
import { useForm } from 'react-hook-form';
import {
  ArrowDownToLine,
  CalendarDays,
  CheckCircle2,
  Pencil,
  PiggyBank,
  Plus,
  Target,
  Trash2,
  Wallet,
} from 'lucide-react';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { ConfirmDialog } from '@/components/ui/ConfirmDialog';
import { EmptyState } from '@/components/ui/EmptyState';
import { ErrorState } from '@/components/ui/ErrorState';
import { Input } from '@/components/ui/Input';
import { LoadingState } from '@/components/ui/LoadingState';
import { Modal } from '@/components/ui/Modal';
import { PageHeader } from '@/components/ui/PageHeader';
import { ProgressBar } from '@/components/ui/ProgressBar';
import { StatCard } from '@/components/ui/StatCard';
import { useToast } from '@/components/ui/toast-context';
import { useFinanceData } from '@/hooks/finance-data-context';
import { isMockApiEnabled } from '@/lib/config';
import { NO_GOALS_MESSAGE } from '@/lib/constants';
import type { Goal, GoalInput } from '@/types';
import {
  computeGoalProgress,
  isGoalAchieved,
} from '@/utils/calculations';
import { formatCurrency } from '@/utils/currency';
import { formatDate, toDate, toISODate } from '@/utils/date';
import { GoalForm } from './components/GoalForm';
import type { ContributionFormValues, GoalFormValues } from './schemas';
import { contributionSchema } from './schemas';

interface GoalOverviewCardProps {
  goal: Goal;
  onContribute: (goal: Goal) => void;
  onDisburse: (goal: Goal) => void;
  onEdit: (goal: Goal) => void;
  onDelete: (goal: Goal) => void;
}

function GoalOverviewCard({
  goal,
  onContribute,
  onDisburse,
  onEdit,
  onDelete,
}: GoalOverviewCardProps) {
  const progress = computeGoalProgress(goal);
  const achieved = isGoalAchieved(goal);
  const remaining = Math.max(0, goal.targetAmount - goal.savedAmount);
  const isOverdue = !achieved && goal.deadline < toISODate(new Date());
  const daysLeft = Math.ceil(
    (toDate(goal.deadline).getTime() - toDate(toISODate(new Date())).getTime()) /
      86_400_000,
  );
  const statusBadge = goal.isDisbursed
    ? { variant: 'success' as const, label: 'Sudah cair' }
    : achieved
      ? { variant: 'warning' as const, label: 'Belum cair' }
      : isOverdue
        ? { variant: 'danger' as const, label: 'Lewat deadline' }
        : { variant: 'primary' as const, label: 'Aktif' };

  return (
    <Card className="flex flex-col gap-4 p-5">
      <div className="flex items-start justify-between gap-3">
        <div className="flex min-w-0 items-start gap-3">
          <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-primary-light text-primary-dark">
            {achieved || goal.isDisbursed ? (
              <CheckCircle2 className="h-5 w-5" aria-hidden="true" />
            ) : (
              <Target className="h-5 w-5" aria-hidden="true" />
            )}
          </span>
          <div className="min-w-0">
            <p className="truncate font-semibold text-ink">{goal.name}</p>
            <p className="mt-0.5 flex items-center gap-1.5 text-xs text-ink-secondary">
              <CalendarDays className="h-3.5 w-3.5" aria-hidden="true" />
              {formatDate(goal.deadline)}
            </p>
          </div>
        </div>
        <Badge variant={statusBadge.variant}>{statusBadge.label}</Badge>
      </div>

      <div className="flex flex-col gap-2">
        <div className="flex items-center justify-between text-xs text-ink-secondary">
          <span>Progres target</span>
          <span className="font-semibold text-ink">{Math.round(progress)}%</span>
        </div>
        <ProgressBar
          value={Math.min(progress, 100)}
          tone={achieved ? 'success' : progress >= 70 ? 'primary' : 'warning'}
        />
        <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1 text-xs">
          <span className="min-w-0 break-words text-ink-secondary">
            Terkumpul{' '}
            <span className="font-semibold text-ink">
              {formatCurrency(goal.savedAmount)}
            </span>
          </span>
          <span className="min-w-0 break-words text-ink-secondary">
            Target{' '}
            <span className="font-semibold text-ink">
              {formatCurrency(goal.targetAmount)}
            </span>
          </span>
        </div>
      </div>

      <p className="text-xs text-ink-secondary">
        {goal.isDisbursed
          ? 'Tabungan sudah dicairkan. Progres target tetap 100%.'
          : achieved
            ? 'Target sudah terkumpul penuh. Cairkan tabungan untuk menandai sudah cair.'
            : daysLeft >= 0
              ? `Sisa ${formatCurrency(remaining)} · ${daysLeft} hari lagi menuju deadline.`
              : `Sisa ${formatCurrency(remaining)} · deadline sudah terlewat.`}
      </p>

      <div className="mt-auto flex flex-wrap items-center justify-between gap-2 border-t border-border pt-3">
        <div className="flex flex-wrap items-center gap-2">
          <Button
            size="sm"
            variant="secondary"
            onClick={() => onContribute(goal)}
            disabled={achieved || goal.isDisbursed}
          >
            <Plus className="h-4 w-4" aria-hidden="true" />
            Setor Tabungan
          </Button>
          {achieved && !goal.isDisbursed ? (
            <Button
              size="sm"
              variant="ghost"
              onClick={() => onDisburse(goal)}
            >
              <ArrowDownToLine className="h-4 w-4" aria-hidden="true" />
              Cairkan
            </Button>
          ) : null}
        </div>
        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={() => onEdit(goal)}
            className="flex h-8 w-8 items-center justify-center rounded-lg text-ink-secondary transition-colors hover:bg-primary-light hover:text-primary-dark"
            aria-label={`Edit target ${goal.name}`}
          >
            <Pencil className="h-4 w-4" aria-hidden="true" />
          </button>
          <button
            type="button"
            onClick={() => onDelete(goal)}
            className="flex h-8 w-8 items-center justify-center rounded-lg text-ink-secondary transition-colors hover:bg-danger/10 hover:text-danger"
            aria-label={`Hapus target ${goal.name}`}
          >
            <Trash2 className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>
      </div>
    </Card>
  );
}

interface SavingsContributionFormProps {
  goal: Goal;
  onSubmit: (amount: number) => Promise<void>;
  onCancel: () => void;
}

function SavingsContributionForm({
  goal,
  onSubmit,
  onCancel,
}: SavingsContributionFormProps) {
  const remaining = Math.max(0, goal.targetAmount - goal.savedAmount);
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<ContributionFormValues>({
    resolver: zodResolver(contributionSchema),
    defaultValues: {
      amount: remaining > 0 ? remaining : undefined,
    },
  });

  return (
    <form
      onSubmit={handleSubmit((values) => onSubmit(values.amount))}
      className="flex flex-col gap-4"
      noValidate
    >
      <div className="rounded-lg bg-background p-4 text-sm">
        <div className="flex items-center justify-between gap-3">
          <span className="text-ink-secondary">Terkumpul</span>
          <span className="font-semibold text-ink">
            {formatCurrency(goal.savedAmount)}
          </span>
        </div>
        <div className="mt-1.5 flex items-center justify-between gap-3">
          <span className="text-ink-secondary">Sisa target</span>
          <span className="font-semibold text-ink">
            {formatCurrency(remaining)}
          </span>
        </div>
      </div>
      <Input
        label="Nominal Setoran (Rp)"
        type="number"
        inputMode="numeric"
        min="0"
        step="1"
        placeholder="cth. 250000"
        hint="Nominal akan ditambahkan ke dana yang sudah terkumpul."
        error={errors.amount?.message}
        {...register('amount')}
      />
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
          Setor Tabungan
        </Button>
      </div>
    </form>
  );
}

export function GoalsPage() {
  const { toast } = useToast();
  const {
    goals,
    isLoading,
    error,
    createGoal,
    updateGoal,
    addGoalContribution,
    disburseGoal,
    deleteGoal,
  } = useFinanceData();
  const isMock = isMockApiEnabled();

  const [formState, setFormState] = useState<{
    open: boolean;
    goal: Goal | null;
  }>({ open: false, goal: null });
  const [contributionGoal, setContributionGoal] = useState<Goal | null>(null);
  const [disbursementGoal, setDisbursementGoal] = useState<Goal | null>(null);
  const [pendingDelete, setPendingDelete] = useState<Goal | null>(null);
  const [isDeleting, setIsDeleting] = useState(false);
  const [isDisbursing, setIsDisbursing] = useState(false);

  const totalTarget = goals.reduce((sum, goal) => sum + goal.targetAmount, 0);
  const totalSaved = goals.reduce((sum, goal) => sum + goal.savedAmount, 0);
  const achievedCount = goals.filter(isGoalAchieved).length;

  const openCreateForm = () => {
    setFormState({ open: true, goal: null });
  };

  const openEditForm = (goal: Goal) => {
    setFormState({ open: true, goal });
  };

  const closeForm = () => {
    setFormState({ open: false, goal: null });
  };

  const handleSubmit = async (values: GoalFormValues) => {
    const input: GoalInput = {
      name: values.name,
      targetAmount: values.targetAmount,
      deadline: values.deadline,
    };

    try {
      if (formState.goal) {
        const updated = await updateGoal(formState.goal.id, input);
        toast({
          title: 'Target diperbarui',
          description: `Target "${updated.name}" telah disimpan.`,
          variant: 'success',
        });
      } else {
        const created = await createGoal(input);
        toast({
          title: 'Target dibuat',
          description: `Target "${created.name}" berhasil ditambahkan.`,
          variant: 'success',
        });
      }

      closeForm();
    } catch (mutationError) {
      toast({
        title: 'Gagal menyimpan target',
        description:
          mutationError instanceof Error
            ? mutationError.message
            : 'Silakan coba lagi.',
        variant: 'error',
      });
    }
  };

  const handleContribution = async (amount: number) => {
    if (!contributionGoal) {
      return;
    }

    try {
      const updated = await addGoalContribution(contributionGoal.id, amount);
      toast({
        title: 'Setoran tabungan tercatat',
        description: `${formatCurrency(amount)} masuk ke target "${updated.name}".`,
        variant: 'success',
      });
      setContributionGoal(null);
    } catch (mutationError) {
      toast({
        title: 'Gagal mencatat setoran tabungan',
        description:
          mutationError instanceof Error
            ? mutationError.message
            : 'Silakan coba lagi.',
        variant: 'error',
      });
    }
  };

  const handleDisburseConfirm = async () => {
    if (!disbursementGoal) {
      return;
    }

    setIsDisbursing(true);

    try {
      const updated = await disburseGoal(disbursementGoal.id);
      toast({
        title: 'Tabungan berhasil dicairkan',
        description: `${formatCurrency(updated.withdrawnAmount)} dari target "${updated.name}" telah masuk ke saldo utama.`,
        variant: 'success',
      });
      setDisbursementGoal(null);
    } catch (mutationError) {
      toast({
        title: 'Gagal mencairkan tabungan',
        description:
          mutationError instanceof Error
            ? mutationError.message
            : 'Silakan coba lagi.',
        variant: 'error',
      });
    } finally {
      setIsDisbursing(false);
    }
  };

  const handleDeleteConfirm = async () => {
    if (!pendingDelete) {
      return;
    }

    setIsDeleting(true);

    try {
      await deleteGoal(pendingDelete.id);
      toast({
        title: 'Target dihapus',
        description: `Target "${pendingDelete.name}" telah dihapus.`,
        variant: 'success',
      });
      setPendingDelete(null);
    } catch (deleteError) {
      toast({
        title: 'Gagal menghapus target',
        description:
          deleteError instanceof Error
            ? deleteError.message
            : 'Silakan coba lagi.',
        variant: 'error',
      });
    } finally {
      setIsDeleting(false);
    }
  };

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title="Target Tabungan"
        description="Rencanakan tujuan keuangan dan pantau progres tabunganmu."
        actions={
          <>
            {isMock ? <Badge variant="primary">Data demo</Badge> : null}
            <Button onClick={openCreateForm}>
              <Plus className="h-4 w-4" aria-hidden="true" />
              Tambah Target
            </Button>
          </>
        }
      />

      {isLoading ? (
        <Card>
          <LoadingState message="Memuat target tabungan..." />
        </Card>
      ) : error ? (
        <Card>
          <ErrorState message={error} />
        </Card>
      ) : goals.length === 0 ? (
        <Card>
          <EmptyState
            icon={Target}
            title="Belum ada target tabungan"
            description={NO_GOALS_MESSAGE}
            action={
              <Button onClick={openCreateForm}>
                <Plus className="h-4 w-4" aria-hidden="true" />
                Buat target pertama
              </Button>
            }
          />
        </Card>
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-3">
            <StatCard
              label="Total Target"
              value={formatCurrency(totalTarget)}
              icon={Target}
              hint={`Dari ${goals.length} target`}
            />
            <StatCard
              label="Total Terkumpul"
              value={formatCurrency(totalSaved)}
              icon={Wallet}
              tone="success"
              hint={
                totalTarget > 0
                  ? `${Math.round((totalSaved / totalTarget) * 100)}% dari total target`
                  : undefined
              }
            />
            <StatCard
              label="Target Tercapai"
              value={`${achievedCount} target`}
              icon={CheckCircle2}
              tone="info"
              hint={`Sisa ${goals.length - achievedCount} target berjalan`}
            />
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            {goals.map((goal) => (
              <GoalOverviewCard
                key={goal.id}
                goal={goal}
                onContribute={setContributionGoal}
                onDisburse={setDisbursementGoal}
                onEdit={openEditForm}
                onDelete={setPendingDelete}
              />
            ))}
          </div>

          <Card className="flex items-start gap-3 p-5">
            <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-primary-light text-primary-dark">
              <PiggyBank className="h-5 w-5" aria-hidden="true" />
            </span>
            <div>
              <p className="font-semibold text-ink">Tips menabung konsisten</p>
              <p className="mt-1 text-sm text-ink-secondary">
                Sisihkan dana di awal bulan, bukan dari sisa pengeluaran. Mulai
                dari nominal kecil yang rutin agar lebih mudah dipertahankan.
              </p>
            </div>
          </Card>
        </>
      )}

      <Modal
        open={formState.open}
        onClose={closeForm}
        title={formState.goal ? 'Edit Target' : 'Tambah Target'}
        description={
          formState.goal
            ? 'Perbarui nama, nominal, atau deadline target tabungan.'
            : 'Tentukan tujuan tabungan dan nominal yang ingin dicapai.'
        }
      >
        <GoalForm
          key={formState.goal?.id ?? 'create'}
          mode={formState.goal ? 'edit' : 'create'}
          initialGoal={formState.goal ?? undefined}
          onSubmit={handleSubmit}
          onCancel={closeForm}
        />
      </Modal>

      <Modal
        open={contributionGoal !== null}
        onClose={() => setContributionGoal(null)}
        title="Setor Tabungan"
        description={
          contributionGoal
            ? `Tambahkan dana ke target "${contributionGoal.name}".`
            : undefined
        }
      >
        {contributionGoal ? (
          <SavingsContributionForm
            key={`contribute-${contributionGoal.id}`}
            goal={contributionGoal}
            mode="contribute"
            onSubmit={handleContribution}
            onCancel={() => setContributionGoal(null)}
          />
        ) : null}
      </Modal>

      <ConfirmDialog
        open={disbursementGoal !== null}
        onClose={() => setDisbursementGoal(null)}
        onConfirm={handleDisburseConfirm}
        title="Cairkan Tabungan"
        description={
          disbursementGoal
            ? `Cairkan seluruh tabungan target "${disbursementGoal.name}" sebesar ${formatCurrency(disbursementGoal.targetAmount)} ke saldo utama? Progres target tetap 100% dan ditandai sudah cair.`
            : ''
        }
        confirmLabel="Cairkan Sekarang"
        tone="primary"
        isLoading={isDisbursing}
      />

      <ConfirmDialog
        open={pendingDelete !== null}
        onClose={() => setPendingDelete(null)}
        onConfirm={handleDeleteConfirm}
        title="Hapus Target"
        description={
          pendingDelete
            ? `Target "${pendingDelete.name}" beserta riwayat progresnya akan dihapus. Tindakan ini tidak dapat dibatalkan.`
            : ''
        }
        confirmLabel="Hapus Target"
        isLoading={isDeleting}
      />
    </div>
  );
}
