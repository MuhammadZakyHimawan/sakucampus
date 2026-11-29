import { MessageCircle, Send } from 'lucide-react';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/Card';
import { EmptyState } from '@/components/ui/EmptyState';
import { PageHeader } from '@/components/ui/PageHeader';
import { Textarea } from '@/components/ui/Textarea';
import { useConsultantChat } from './useConsultantChat';

export function ConsultantPage() {
  const {
    turns,
    draft,
    setDraft,
    isSending,
    error,
    mode,
    handleSubmit,
    handleKeyDown,
  } = useConsultantChat();

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title="Konsultan Keuangan"
        description="Tanyakan kondisi keuanganmu dalam bahasa sehari-hari. Jawaban memakai ringkasan data dari aplikasi."
        actions={
          <Badge variant={mode === 'gemini' ? 'success' : 'warning'}>
            {mode === 'gemini' ? 'Gemini aktif' : 'Mode demo'}
          </Badge>
        }
      />

      <Card>
        <CardHeader>
          <div>
            <CardTitle>Obrolan konsultan</CardTitle>
            <CardDescription>
              Contoh: “Bagaimana caranya supaya uang sakuku tidak habis sebelum
              akhir bulan?”
            </CardDescription>
          </div>
        </CardHeader>
        <CardContent>
          {turns.length === 0 ? (
            <EmptyState
              icon={MessageCircle}
              title="Belum ada pertanyaan"
              description="Tulis pertanyaan pertamamu di bawah ini."
            />
          ) : (
            <div
              role="log"
              aria-label="Riwayat obrolan konsultan"
              className="mb-4 flex max-h-[420px] flex-col gap-3 overflow-y-auto rounded-lg bg-background p-4"
            >
              {turns.map((turn, index) => (
                <div
                  key={`${turn.role}-${index}`}
                  className={
                    turn.role === 'user'
                      ? 'ml-auto max-w-[85%] rounded-lg bg-primary px-3 py-2 text-sm text-white'
                      : 'mr-auto max-w-[85%] rounded-lg border border-border bg-surface px-3 py-2 text-sm text-ink'
                  }
                >
                  <p className="mb-1 text-xs font-semibold opacity-80">
                    {turn.role === 'user' ? 'Kamu' : 'Konsultan'}
                  </p>
                  <p className="whitespace-pre-line leading-relaxed">
                    {turn.content}
                  </p>
                </div>
              ))}
            </div>
          )}

          {error ? (
            <p className="mb-3 text-sm font-medium text-danger" role="alert">
              {error}
            </p>
          ) : null}

          <form onSubmit={handleSubmit} className="flex flex-col gap-3">
            <Textarea
              label="Pertanyaanmu"
              placeholder="Tanya tentang anggaran, saldo, atau kebiasaan belanjamu..."
              value={draft}
              onChange={(event) => setDraft(event.target.value)}
              onKeyDown={handleKeyDown}
              maxLength={500}
              disabled={isSending}
            />
            <div className="flex items-center justify-between gap-3">
              <p className="text-xs text-ink-secondary">
                Maksimal 500 karakter. Riwayat tidak disimpan permanen.
              </p>
              <Button type="submit" isLoading={isSending} disabled={!draft.trim()}>
                <Send className="h-4 w-4" aria-hidden="true" />
                Kirim
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
