import { useEffect, useMemo, useState } from 'react';
import { Download, Eye, RefreshCw } from 'lucide-react';
import { CashflowChart } from '@/components/charts/CashflowChart';
import { CategoryChart } from '@/components/charts/CategoryChart';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { ErrorState } from '@/components/ui/ErrorState';
import { LoadingState } from '@/components/ui/LoadingState';
import { PageHeader } from '@/components/ui/PageHeader';
import { PeriodFilter } from '@/components/ui/PeriodFilter';
import { useToast } from '@/components/ui/toast-context';
import { useAuth } from '@/features/auth/auth-context';
import { useFinanceData } from '@/hooks/finance-data-context';
import { cn } from '@/lib/cn';
import { isMockApiEnabled } from '@/lib/config';
import { DEMO_USER } from '@/mocks/users';
import {
  buildDashboardData,
  downloadReportPdf,
  fetchDashboardSummary,
  previewReportPdf,
} from '@/services/analytics.service';
import type { DashboardData, FinancialStatus, PeriodPreset } from '@/types';
import { formatDate } from '@/utils/date';
import { getFirstName } from '@/utils/text';
import { BudgetOverview } from './components/BudgetOverview';
import { FinancialInsights } from './components/FinancialInsights';
import { RecentTransactions } from './components/RecentTransactions';
import { SummaryCards } from './components/SummaryCards';

const STATUS_CONFIG: Record<
  FinancialStatus,
  { label: string; variant: 'success' | 'warning' | 'danger' }
> = {
  normal: { label: 'Status: Normal', variant: 'success' },
  warning: { label: 'Status: Waspada', variant: 'warning' },
  critical: { label: 'Status: Kritis', variant: 'danger' },
};

function getErrorMessage(error: unknown, fallback: string): string {
  return error instanceof Error && error.message ? error.message : fallback;
}

export function DashboardPage() {
  const { user } = useAuth();
  const { toast } = useToast();
  const {
    transactions,
    budgets,
    financeSettings,
    syncVersion,
    isLoading,
    isRefreshing,
    refresh,
  } = useFinanceData();
  const isMock = isMockApiEnabled();
  const activeUser = isMock ? (user ?? DEMO_USER) : user;

  const [period, setPeriod] = useState<PeriodPreset>(
    () => financeSettings.period,
  );
  const [serverDashboard, setServerDashboard] = useState<DashboardData | null>(
    null,
  );
  const [dashboardError, setDashboardError] = useState<string | null>(null);
  const [analyticsReload, setAnalyticsReload] = useState(0);
  const [isPdfPreviewing, setIsPdfPreviewing] = useState(false);
  const [isPdfDownloading, setIsPdfDownloading] = useState(false);

  useEffect(() => {
    setPeriod(financeSettings.period);
  }, [financeSettings.period]);

  useEffect(() => {
    if (isMock || !user?.id) {
      setServerDashboard(null);
      setDashboardError(null);
      return;
    }

    let cancelled = false;

    setDashboardError(null);
    fetchDashboardSummary(period)
      .then((data) => {
        if (!cancelled) {
          setServerDashboard(data);
          setDashboardError(null);
        }
      })
      .catch((loadError: unknown) => {
        if (cancelled) {
          return;
        }

        const message = getErrorMessage(
          loadError,
          'Ringkasan keuangan gagal dimuat.',
        );
        setServerDashboard(null);
        setDashboardError(message);
        toast({
          title: 'Gagal memuat ringkasan keuangan',
          description: message,
          variant: 'error',
        });
      });

    return () => {
      cancelled = true;
    };
  }, [isMock, user?.id, period, syncVersion, analyticsReload, toast]);

  const fallbackDashboard = useMemo(() => {
    if (!activeUser) {
      return null;
    }

    return buildDashboardData({
      user: activeUser,
      transactions,
      budgets,
      preset: period,
    });
  }, [activeUser, period, transactions, budgets]);

  const dashboard =
    !isMock && serverDashboard && serverDashboard.period === period
      ? serverDashboard
      : isMock
        ? fallbackDashboard
        : null;

  const activeStatus: FinancialStatus =
    dashboard?.summary.financialStatus ?? 'normal';
  const statusBadge = STATUS_CONFIG[activeStatus];

  const handleSync = async () => {
    await refresh();
    toast({
      title: 'Data disinkronkan',
      description:
        'Transaksi, anggaran, dan status terbaru (termasuk dari Telegram) telah dimuat.',
      variant: 'success',
    });
  };

  const handlePreviewPdf = async () => {
    setIsPdfPreviewing(true);
    try {
      await previewReportPdf({ preset: period });
      toast({
        title: 'Membuka pratinjau PDF',
        description: 'Laporan keuangan dibuka pada tab baru.',
        variant: 'info',
      });
    } catch (pdfError) {
      toast({
        title: 'Gagal membuka PDF',
        description:
          pdfError instanceof Error
            ? pdfError.message
            : 'Silakan coba lagi beberapa saat.',
        variant: 'error',
      });
    } finally {
      setIsPdfPreviewing(false);
    }
  };

  const handleDownloadPdf = async () => {
    setIsPdfDownloading(true);
    try {
      const filename = await downloadReportPdf({ preset: period });
      toast({
        title: 'Laporan PDF diunduh',
        description: `File ${filename} berhasil disimpan.`,
        variant: 'success',
      });
    } catch (pdfError) {
      toast({
        title: 'Gagal mengunduh PDF',
        description:
          pdfError instanceof Error
            ? pdfError.message
            : 'Silakan coba lagi beberapa saat.',
        variant: 'error',
      });
    } finally {
      setIsPdfDownloading(false);
    }
  };

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title={activeUser ? `Halo, ${getFirstName(activeUser.name)}` : 'Halo'}
        description={
          dashboard
            ? `Ringkasan keuanganmu untuk ${dashboard.range.label.toLowerCase()} · ${formatDate(
                dashboard.range.start,
              )} – ${formatDate(dashboard.range.end)}.`
            : 'Ringkasan keuanganmu akan ditampilkan setelah data tersedia.'
        }
        actions={
          <>
            {isMock ? (
              <Badge variant="primary">Data demo</Badge>
            ) : (
              <Badge variant={statusBadge.variant}>{statusBadge.label}</Badge>
            )}
            <PeriodFilter value={period} onChange={setPeriod} />
            {!isMock ? (
              <>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={handleSync}
                  disabled={isRefreshing}
                  aria-label="Sinkronkan data terbaru"
                >
                  <RefreshCw
                    className={cn('h-4 w-4', isRefreshing && 'animate-spin')}
                    aria-hidden="true"
                  />
                  Sinkronkan
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={handlePreviewPdf}
                  isLoading={isPdfPreviewing}
                >
                  <Eye className="h-4 w-4" aria-hidden="true" />
                  Lihat PDF
                </Button>
                <Button
                  size="sm"
                  onClick={handleDownloadPdf}
                  isLoading={isPdfDownloading}
                >
                  <Download className="h-4 w-4" aria-hidden="true" />
                  Unduh PDF
                </Button>
              </>
            ) : null}
          </>
        }
      />

      {isLoading ? (
        <Card>
          <LoadingState message="Memuat ringkasan keuangan..." />
        </Card>
      ) : !isMock && dashboardError ? (
        <Card>
          <ErrorState
            title="Gagal memuat ringkasan keuangan"
            message={dashboardError}
            onRetry={() => setAnalyticsReload((value) => value + 1)}
          />
        </Card>
      ) : !dashboard ? (
        <Card>
          <ErrorState
            title="Data belum tersedia"
            message="Ringkasan keuangan tidak dapat ditampilkan. Periksa sesi dan koneksi backend kamu."
          />
        </Card>
      ) : (
        <>
          <SummaryCards summary={dashboard.summary} />

          <div className="grid gap-4 xl:grid-cols-3">
            <CashflowChart
              data={dashboard.cashflow}
              className="xl:col-span-2"
            />
            <CategoryChart categories={dashboard.categories} />
          </div>

          <div className="grid gap-4 xl:grid-cols-3">
            <BudgetOverview
              items={dashboard.budgets}
              className="xl:col-span-2"
            />
            <FinancialInsights insights={dashboard.insights} />
          </div>

          <RecentTransactions transactions={dashboard.recentTransactions} />
        </>
      )}
    </div>
  );
}
