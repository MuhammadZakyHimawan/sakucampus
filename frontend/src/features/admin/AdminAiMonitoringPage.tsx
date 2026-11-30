import { useCallback, useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  Bot,
  ChevronLeft,
  ChevronRight,
  Play,
  ShieldAlert,
} from 'lucide-react';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/ui/EmptyState';
import { ErrorState } from '@/components/ui/ErrorState';
import { LoadingState } from '@/components/ui/LoadingState';
import { Modal } from '@/components/ui/Modal';
import { PageHeader } from '@/components/ui/PageHeader';
import { Select } from '@/components/ui/Select';
import { StatCard } from '@/components/ui/StatCard';
import { Textarea } from '@/components/ui/Textarea';
import { useToast } from '@/components/ui/toast-context';
import { useAuth } from '@/features/auth/auth-context';
import {
  getAiMonitoringLogs,
  getAiMonitoringSummary,
  testGemini,
} from '@/services/admin-monitoring.service';
import type {
  AiMonitoringLogs,
  AiMonitoringSummary,
  AiSource,
  AiStatus,
  GeminiTestResult,
} from '@/types';
import { formatDateTime } from '@/utils/date';

const PAGE_SIZE = 20;
const numberFormatter = new Intl.NumberFormat('id-ID');

function formatPercent(value: number): string {
  return `${numberFormatter.format(Math.round(value * 100))}%`;
}

function formatCost(value: number): string {
  if (!value) {
    return 'Rp 0';
  }
  return `Rp ${numberFormatter.format(value)}`;
}

export function AdminAiMonitoringPage() {
  const { user } = useAuth();
  const { toast } = useToast();
  const [days, setDays] = useState(30);
  const [source, setSource] = useState<AiSource | 'all'>('all');
  const [status, setStatus] = useState<AiStatus | 'all'>('all');
  const [offset, setOffset] = useState(0);
  const [summary, setSummary] = useState<AiMonitoringSummary | null>(null);
  const [logs, setLogs] = useState<AiMonitoringLogs>({
    items: [],
    total: 0,
    limit: PAGE_SIZE,
    offset: 0,
  });
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [testOpen, setTestOpen] = useState(false);
  const [prompt, setPrompt] = useState('');
  const [testError, setTestError] = useState<string | null>(null);
  const [testResult, setTestResult] = useState<GeminiTestResult | null>(null);
  const [isTesting, setIsTesting] = useState(false);

  const loadData = useCallback(async () => {
    if (!user?.isAdmin) {
      return;
    }

    setIsLoading(true);
    try {
      const [summaryData, logData] = await Promise.all([
        getAiMonitoringSummary(days, source),
        getAiMonitoringLogs({
          days,
          source,
          status,
          limit: PAGE_SIZE,
          offset,
        }),
      ]);
      setSummary(summaryData);
      setLogs(logData);
      setError(null);
    } catch (loadError) {
      setError(
        loadError instanceof Error
          ? loadError.message
          : 'Data monitoring AI gagal dimuat.',
      );
    } finally {
      setIsLoading(false);
    }
  }, [days, offset, source, status, user?.isAdmin]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  if (!user?.isAdmin) {
    return (
      <div className="flex flex-col gap-6">
        <PageHeader
          title="Monitoring AI"
          description="Pantau pemakaian Gemini dan NLP lokal SakuCampus."
        />
        <Card>
          <EmptyState
            icon={ShieldAlert}
            title="Akses terbatas"
            description="Halaman ini hanya tersedia untuk akun admin."
            action={
              <Link
                to="/dashboard"
                className="inline-flex h-11 items-center justify-center rounded-lg border border-border bg-surface px-4 text-sm font-semibold text-ink transition-colors hover:border-primary hover:text-primary"
              >
                Kembali ke dashboard
              </Link>
            }
          />
        </Card>
      </div>
    );
  }

  const handleTestGemini = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!prompt.trim()) {
      setTestError('Prompt wajib diisi.');
      return;
    }

    setIsTesting(true);
    setTestError(null);
    try {
      const result = await testGemini(prompt.trim());
      setTestResult(result);
      toast({
        title: 'Gemini berhasil diuji',
        description: `Model ${result.model} merespons dengan ${result.tokensIn + result.tokensOut} token.`,
        variant: 'success',
      });
      await loadData();
    } catch (submitError) {
      const message =
        submitError instanceof Error
          ? submitError.message
          : 'Pengujian Gemini gagal.';
      setTestError(message);
      toast({
        title: 'Pengujian Gemini gagal',
        description: message,
        variant: 'error',
      });
    } finally {
      setIsTesting(false);
    }
  };

  const changeFilter = <T,>(setter: (value: T) => void, value: T) => {
    setter(value);
    setOffset(0);
  };

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title="Monitoring AI"
        description="Pantau request, tingkat keberhasilan, token, dan estimasi biaya pemakaian AI."
        actions={
          <Button
            onClick={() => {
              setTestOpen(true);
              setTestError(null);
            }}
          >
            <Play className="h-4 w-4" aria-hidden="true" />
            Uji Gemini
          </Button>
        }
      />

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Total request"
          value={numberFormatter.format(summary?.totalRequests ?? 0)}
          icon={Activity}
          hint={`${summary?.successfulRequests ?? 0} sukses · ${summary?.failedRequests ?? 0} gagal`}
        />
        <StatCard
          label="Success rate"
          value={formatPercent(summary?.successRate ?? 0)}
          icon={Activity}
          tone="success"
          hint={`Periode ${days} hari terakhir`}
        />
        <StatCard
          label="Total token"
          value={numberFormatter.format(summary?.totalTokens ?? 0)}
          icon={Bot}
          tone="info"
          hint={`Input ${numberFormatter.format(summary?.totalTokensIn ?? 0)} · output ${numberFormatter.format(summary?.totalTokensOut ?? 0)}`}
        />
        <StatCard
          label="Estimasi biaya"
          value={formatCost(summary?.estimatedCost ?? 0)}
          icon={Bot}
          tone="warning"
          hint="Berdasarkan tarif token yang dikonfigurasi"
        />
      </div>

      <Card className="p-4">
        <div className="grid gap-3 sm:grid-cols-3">
          <Select
            label="Periode"
            value={days}
            onChange={(event) => changeFilter(setDays, Number(event.target.value))}
          >
            <option value={7}>7 hari terakhir</option>
            <option value={30}>30 hari terakhir</option>
            <option value={90}>90 hari terakhir</option>
          </Select>
          <Select
            label="Sumber"
            value={source}
            onChange={(event) =>
              changeFilter(setSource, event.target.value as AiSource | 'all')
            }
          >
            <option value="all">Semua sumber</option>
            <option value="gemini">Gemini</option>
            <option value="nlp_local">NLP lokal</option>
          </Select>
          <Select
            label="Status"
            value={status}
            onChange={(event) =>
              changeFilter(setStatus, event.target.value as AiStatus | 'all')
            }
          >
            <option value="all">Semua status</option>
            <option value="success">Sukses</option>
            <option value="failure">Gagal</option>
          </Select>
        </div>
      </Card>

      {isLoading ? (
        <Card>
          <LoadingState message="Memuat monitoring AI..." />
        </Card>
      ) : error ? (
        <Card>
          <ErrorState
            title="Monitoring AI gagal dimuat"
            message={error}
            onRetry={() => {
              void loadData();
            }}
          />
        </Card>
      ) : logs.items.length === 0 ? (
        <Card>
          <EmptyState
            icon={Activity}
            title="Belum ada aktivitas AI"
            description="Pemakaian Gemini dan NLP lokal akan tampil di sini setelah ada request."
          />
        </Card>
      ) : (
        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full min-w-[900px] text-left text-sm">
              <thead className="bg-background text-xs uppercase tracking-wide text-ink-secondary">
                <tr>
                  <th className="px-4 py-3 font-semibold">Waktu</th>
                  <th className="px-4 py-3 font-semibold">Sumber</th>
                  <th className="px-4 py-3 font-semibold">Aktivitas</th>
                  <th className="px-4 py-3 font-semibold">Model</th>
                  <th className="px-4 py-3 font-semibold">Admin</th>
                  <th className="px-4 py-3 font-semibold">Status</th>
                  <th className="px-4 py-3 font-semibold">Token</th>
                  <th className="px-4 py-3 font-semibold">Estimasi</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {logs.items.map((item) => (
                  <tr key={item.id}>
                    <td className="whitespace-nowrap px-4 py-3 text-ink-secondary">
                      {formatDateTime(item.createdAt)}
                    </td>
                    <td className="px-4 py-3">
                      <Badge
                        variant={item.source === 'gemini' ? 'info' : 'primary'}
                      >
                        {item.source === 'gemini' ? 'Gemini' : 'NLP lokal'}
                      </Badge>
                    </td>
                    <td className="px-4 py-3 text-ink-secondary">{item.operation}</td>
                    <td className="px-4 py-3 text-ink">{item.modelName}</td>
                    <td className="px-4 py-3 text-ink-secondary">
                      {item.actorEmail ?? '-'}
                    </td>
                    <td className="px-4 py-3">
                      <Badge
                        variant={item.success ? 'success' : 'danger'}
                      >
                        {item.success ? 'Sukses' : 'Gagal'}
                      </Badge>
                      {item.errorType ? (
                        <p className="mt-1 text-xs text-danger">{item.errorType}</p>
                      ) : null}
                    </td>
                    <td className="px-4 py-3 text-ink-secondary">
                      {numberFormatter.format(item.tokensIn)} /{' '}
                      {numberFormatter.format(item.tokensOut)}
                    </td>
                    <td className="px-4 py-3 text-ink-secondary">
                      {formatCost(item.estimatedCost)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="flex items-center justify-between gap-3 border-t border-border px-4 py-3">
            <p className="text-xs text-ink-secondary">
              {numberFormatter.format(logs.offset + 1)}–
              {numberFormatter.format(
                Math.min(logs.offset + logs.items.length, logs.total),
              )}{' '}
              dari {numberFormatter.format(logs.total)} request
            </p>
            <div className="flex gap-2">
              <Button
                variant="outline"
                size="sm"
                disabled={offset === 0}
                onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
              >
                <ChevronLeft className="h-4 w-4" aria-hidden="true" />
                Sebelumnya
              </Button>
              <Button
                variant="outline"
                size="sm"
                disabled={offset + PAGE_SIZE >= logs.total}
                onClick={() => setOffset(offset + PAGE_SIZE)}
              >
                Berikutnya
                <ChevronRight className="h-4 w-4" aria-hidden="true" />
              </Button>
            </div>
          </div>
        </Card>
      )}

      <Modal
        open={testOpen}
        onClose={() => setTestOpen(false)}
        title="Uji Gemini"
        description="Kirim prompt singkat untuk memverifikasi kunci API dan mencatat pemakaian token."
        size="lg"
      >
        <form onSubmit={handleTestGemini} className="flex flex-col gap-4">
          <Textarea
            label="Prompt"
            placeholder="cth. Klasifikasikan transaksi: makan siang 25rb"
            value={prompt}
            onChange={(event) => setPrompt(event.target.value)}
            error={testError ?? undefined}
          />
          {testResult ? (
            <div className="rounded-lg border border-border bg-background p-3 text-sm">
              <p className="font-semibold text-ink">Respons {testResult.model}</p>
              <p className="mt-1 whitespace-pre-wrap text-ink-secondary">
                {testResult.text}
              </p>
              <p className="mt-2 text-xs text-ink-secondary">
                Token: {numberFormatter.format(testResult.tokensIn)} input ·{' '}
                {numberFormatter.format(testResult.tokensOut)} output · Estimasi{' '}
                {formatCost(testResult.estimatedCost)}
              </p>
            </div>
          ) : null}
          <div className="flex justify-end gap-2">
            <Button
              type="button"
              variant="outline"
              onClick={() => setTestOpen(false)}
            >
              Tutup
            </Button>
            <Button type="submit" disabled={isTesting}>
              {isTesting ? 'Menguji...' : 'Kirim prompt'}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
