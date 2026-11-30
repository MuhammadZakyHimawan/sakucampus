import { useCallback, useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import { Link } from 'react-router-dom';
import {
  ChevronLeft,
  ChevronRight,
  Search,
  ShieldAlert,
  ShieldCheck,
} from 'lucide-react';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/ui/EmptyState';
import { ErrorState } from '@/components/ui/ErrorState';
import { Input } from '@/components/ui/Input';
import { LoadingState } from '@/components/ui/LoadingState';
import { PageHeader } from '@/components/ui/PageHeader';
import { Select } from '@/components/ui/Select';
import { StatCard } from '@/components/ui/StatCard';
import { useAuth } from '@/features/auth/auth-context';
import {
  getSecurityLogs,
  getSecuritySummary,
} from '@/services/admin-monitoring.service';
import type {
  SecurityEvent,
  SecurityLogs,
  SecurityStatus,
  SecuritySummary,
} from '@/types';
import { formatDateTime } from '@/utils/date';

const PAGE_SIZE = 20;
const numberFormatter = new Intl.NumberFormat('id-ID');

const EVENT_LABELS: Record<SecurityEvent, string> = {
  login_success: 'Login sukses',
  login_failed: 'Login gagal',
  logout: 'Logout',
};

export function AdminSecurityLogPage() {
  const { user } = useAuth();
  const [days, setDays] = useState(90);
  const [event, setEvent] = useState<SecurityEvent | 'all'>('all');
  const [status, setStatus] = useState<SecurityStatus | 'all'>('all');
  const [searchDraft, setSearchDraft] = useState('');
  const [search, setSearch] = useState('');
  const [offset, setOffset] = useState(0);
  const [summary, setSummary] = useState<SecuritySummary | null>(null);
  const [logs, setLogs] = useState<SecurityLogs>({
    items: [],
    total: 0,
    limit: PAGE_SIZE,
    offset: 0,
  });
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    if (!user?.isAdmin) {
      return;
    }

    setIsLoading(true);
    try {
      const [summaryData, logData] = await Promise.all([
        getSecuritySummary(days),
        getSecurityLogs({
          days,
          event,
          status,
          search,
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
          : 'Security log gagal dimuat.',
      );
    } finally {
      setIsLoading(false);
    }
  }, [days, event, offset, search, status, user?.isAdmin]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  if (!user?.isAdmin) {
    return (
      <div className="flex flex-col gap-6">
        <PageHeader
          title="Security Log"
          description="Audit aktivitas login dan logout akun SakuCampus."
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

  const handleSearch = (formEvent: FormEvent<HTMLFormElement>) => {
    formEvent.preventDefault();
    setSearch(searchDraft.trim());
    setOffset(0);
  };

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title="Security Log"
        description="Lihat waktu, akun yang dicoba, aktivitas, status, alamat IP, dan perangkat. Data disimpan 90 hari."
      />

      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          label="Total aktivitas"
          value={numberFormatter.format(summary?.totalEvents ?? 0)}
          icon={ShieldCheck}
          hint={`Periode ${days} hari terakhir`}
        />
        <StatCard
          label="Sukses"
          value={numberFormatter.format(summary?.successCount ?? 0)}
          icon={ShieldCheck}
          tone="success"
        />
        <StatCard
          label="Gagal"
          value={numberFormatter.format(summary?.failureCount ?? 0)}
          icon={ShieldAlert}
          tone="danger"
        />
        <StatCard
          label="Login gagal"
          value={numberFormatter.format(summary?.failedLoginCount ?? 0)}
          icon={ShieldAlert}
          tone="warning"
        />
      </div>

      <Card className="p-4">
        <form
          onSubmit={handleSearch}
          className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4"
        >
          <Select
            label="Periode"
            value={days}
            onChange={(selectEvent) => {
              setDays(Number(selectEvent.target.value));
              setOffset(0);
            }}
          >
            <option value={7}>7 hari terakhir</option>
            <option value={30}>30 hari terakhir</option>
            <option value={90}>90 hari terakhir</option>
          </Select>
          <Select
            label="Aktivitas"
            value={event}
            onChange={(selectEvent) => {
              setEvent(selectEvent.target.value as SecurityEvent | 'all');
              setOffset(0);
            }}
          >
            <option value="all">Semua aktivitas</option>
            <option value="login_success">Login sukses</option>
            <option value="login_failed">Login gagal</option>
            <option value="logout">Logout</option>
          </Select>
          <Select
            label="Status"
            value={status}
            onChange={(selectEvent) => {
              setStatus(selectEvent.target.value as SecurityStatus | 'all');
              setOffset(0);
            }}
          >
            <option value="all">Semua status</option>
            <option value="success">Sukses</option>
            <option value="failure">Gagal</option>
          </Select>
          <div className="flex items-end gap-2">
            <Input
              label="Cari email / IP"
              placeholder="email atau alamat IP"
              value={searchDraft}
              onChange={(inputEvent) => setSearchDraft(inputEvent.target.value)}
            />
            <Button type="submit" variant="outline" aria-label="Terapkan pencarian">
              <Search className="h-4 w-4" aria-hidden="true" />
            </Button>
          </div>
        </form>
      </Card>

      {isLoading ? (
        <Card>
          <LoadingState message="Memuat security log..." />
        </Card>
      ) : error ? (
        <Card>
          <ErrorState
            title="Security log gagal dimuat"
            message={error}
            onRetry={() => {
              void loadData();
            }}
          />
        </Card>
      ) : logs.items.length === 0 ? (
        <Card>
          <EmptyState
            icon={ShieldCheck}
            title="Belum ada aktivitas"
            description="Aktivitas login dan logout akan tampil di sini."
          />
        </Card>
      ) : (
        <Card className="overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full min-w-[1100px] text-left text-sm">
              <thead className="bg-background text-xs uppercase tracking-wide text-ink-secondary">
                <tr>
                  <th className="px-4 py-3 font-semibold">Waktu</th>
                  <th className="px-4 py-3 font-semibold">Username / actor</th>
                  <th className="px-4 py-3 font-semibold">Akun yang dicoba</th>
                  <th className="px-4 py-3 font-semibold">Aktivitas</th>
                  <th className="px-4 py-3 font-semibold">Status</th>
                  <th className="px-4 py-3 font-semibold">IP address</th>
                  <th className="px-4 py-3 font-semibold">Device</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {logs.items.map((item) => (
                  <tr key={item.id}>
                    <td className="whitespace-nowrap px-4 py-3 text-ink-secondary">
                      {formatDateTime(item.createdAt)}
                    </td>
                    <td className="px-4 py-3 text-ink">
                      {item.actorEmail ?? 'Anonim'}
                    </td>
                    <td className="px-4 py-3 text-ink-secondary">
                      {item.targetEmail ?? '-'}
                    </td>
                    <td className="px-4 py-3 text-ink">
                      {EVENT_LABELS[item.event]}
                    </td>
                    <td className="px-4 py-3">
                      <Badge
                        variant={item.status === 'success' ? 'success' : 'danger'}
                      >
                        {item.status === 'success' ? 'Sukses' : 'Gagal'}
                      </Badge>
                      {item.failureReason ? (
                        <p className="mt-1 text-xs text-danger">
                          {item.failureReason}
                        </p>
                      ) : null}
                    </td>
                    <td className="px-4 py-3 text-ink-secondary">
                      {item.ipAddress ?? '-'}
                    </td>
                    <td className="px-4 py-3 text-ink-secondary">
                      {item.device ?? '-'}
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
              dari {numberFormatter.format(logs.total)} aktivitas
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
    </div>
  );
}
