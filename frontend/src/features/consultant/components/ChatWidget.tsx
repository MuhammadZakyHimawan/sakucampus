import { useEffect, useRef, useState } from 'react';
import { MessageCircle, Send, X } from 'lucide-react';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Textarea } from '@/components/ui/Textarea';
import { useLocation } from 'react-router-dom';
import { useConsultantChat } from '../useConsultantChat';

export function ChatWidget() {
  const { pathname } = useLocation();
  const [open, setOpen] = useState(false);
  const launcherRef = useRef<HTMLButtonElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const logRef = useRef<HTMLDivElement>(null);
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

  useEffect(() => {
    if (open) {
      inputRef.current?.focus();
    }
  }, [open]);

  useEffect(() => {
    if (!open) {
      return;
    }

    function handleEscape(event: KeyboardEvent) {
      if (event.key === 'Escape') {
        setOpen(false);
        launcherRef.current?.focus();
      }
    }

    document.addEventListener('keydown', handleEscape);
    return () => document.removeEventListener('keydown', handleEscape);
  }, [open]);

  useEffect(() => {
    if (open && logRef.current) {
      logRef.current.scrollTop = logRef.current.scrollHeight;
    }
  }, [open, turns]);

  if (pathname === '/consultant') {
    return null;
  }

  function closeChat() {
    setOpen(false);
    launcherRef.current?.focus();
  }

  return (
    <div className="fixed bottom-[max(1rem,env(safe-area-inset-bottom))] right-4 z-[45] flex flex-col items-end sm:right-6">
      {open ? (
        <section
          aria-label="Obrolan konsultan"
          className="absolute bottom-[4.5rem] right-0 flex max-h-[min(70dvh,32rem)] w-[min(22rem,calc(100vw-2rem))] animate-slide-up flex-col overflow-hidden rounded-2xl border border-border bg-surface shadow-xl"
        >
          <div className="flex items-center justify-between gap-3 border-b border-border px-4 py-3">
            <div className="flex min-w-0 items-center gap-2">
              <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-primary-light text-primary-dark">
                <MessageCircle className="h-4 w-4" aria-hidden="true" />
              </span>
              <div className="min-w-0">
                <p className="truncate text-sm font-semibold text-ink">
                  Konsultan SakuCampus
                </p>
                <Badge
                  variant={mode === 'gemini' ? 'success' : 'warning'}
                  className="mt-1"
                >
                  {mode === 'gemini' ? 'Gemini aktif' : 'Mode demo'}
                </Badge>
              </div>
            </div>
            <button
              type="button"
              onClick={closeChat}
              className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg text-ink-secondary transition-colors hover:bg-background hover:text-ink"
              aria-label="Tutup obrolan"
            >
              <X className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>

          <div
            ref={logRef}
            role="log"
            aria-label="Riwayat obrolan konsultan"
            className="flex min-h-0 flex-1 flex-col gap-2 overflow-y-auto bg-background/60 px-3 py-3"
          >
            {turns.length === 0 ? (
              <p className="m-auto max-w-[14rem] text-center text-xs text-ink-secondary">
                Tanya apa saja soal anggaran, saldo, atau kebiasaan belanjamu.
              </p>
            ) : (
              turns.map((turn, index) => (
                <div
                  key={`${turn.role}-${index}`}
                  className={
                    turn.role === 'user'
                      ? 'ml-auto max-w-[85%] rounded-2xl rounded-br-sm bg-primary px-3 py-2 text-xs leading-relaxed text-white'
                      : 'mr-auto max-w-[85%] rounded-2xl rounded-bl-sm border border-border bg-surface px-3 py-2 text-xs leading-relaxed text-ink'
                  }
                >
                  <p className="mb-0.5 font-semibold opacity-80">
                    {turn.role === 'user' ? 'Kamu' : 'Konsultan'}
                  </p>
                  <p className="whitespace-pre-line">{turn.content}</p>
                </div>
              ))
            )}
          </div>

          {error ? (
            <p className="px-3 pb-2 text-xs font-medium text-danger" role="alert">
              {error}
            </p>
          ) : null}

          <form
            onSubmit={handleSubmit}
            className="flex items-end gap-2 border-t border-border p-3"
          >
            <Textarea
              ref={inputRef}
              aria-label="Pertanyaanmu"
              placeholder="Tanya konsultan..."
              rows={1}
              value={draft}
              onChange={(event) => setDraft(event.target.value)}
              onKeyDown={handleKeyDown}
              maxLength={500}
              disabled={isSending}
              className="min-h-0 resize-none py-2"
            />
            <Button
              type="submit"
              size="sm"
              className="h-9 w-9 shrink-0 px-0"
              isLoading={isSending}
              disabled={!draft.trim()}
              aria-label="Kirim pertanyaan"
            >
              {isSending ? null : <Send className="h-4 w-4" aria-hidden="true" />}
            </Button>
          </form>
        </section>
      ) : null}

      <button
        ref={launcherRef}
        type="button"
        onClick={() => setOpen((current) => !current)}
        className="flex h-14 w-14 items-center justify-center rounded-full bg-primary text-white shadow-lg transition-colors hover:bg-primary-dark focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary/40"
        aria-label={open ? 'Tutup konsultan' : 'Buka konsultan'}
        aria-expanded={open}
      >
        {open ? (
          <X className="h-6 w-6" aria-hidden="true" />
        ) : (
          <MessageCircle className="h-6 w-6" aria-hidden="true" />
        )}
      </button>
    </div>
  );
}
