import { useState } from 'react';
import type { FormEvent, KeyboardEvent } from 'react';
import { MOCK_API_ENABLED } from '@/lib/config';
import { askConsultant } from '@/services/consultant.service';
import type { ConsultantChatResponse, ConsultantTurn } from '@/types';

export function useConsultantChat() {
  const [turns, setTurns] = useState<ConsultantTurn[]>([]);
  const [draft, setDraft] = useState('');
  const [isSending, setIsSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [lastMode, setLastMode] = useState<ConsultantChatResponse['mode'] | null>(
    null,
  );

  const mode = lastMode ?? (MOCK_API_ENABLED ? 'fallback' : 'gemini');

  async function send(message: string) {
    const trimmed = message.trim();
    if (!trimmed || isSending) {
      return;
    }

    const history = turns.slice(-6);
    setTurns((current) => [...current, { role: 'user', content: trimmed }]);
    setDraft('');
    setIsSending(true);
    setError(null);

    try {
      const result = await askConsultant(trimmed, history);
      setTurns((current) => [...current, { role: 'assistant', content: result.answer }]);
      setLastMode(result.mode);
    } catch (sendError) {
      setError(
        sendError instanceof Error
          ? sendError.message
          : 'Konsultan gagal menjawab. Coba lagi.',
      );
    } finally {
      setIsSending(false);
    }
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    await send(draft);
  }

  function handleKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      void send(draft);
    }
  }

  return {
    turns,
    draft,
    setDraft,
    isSending,
    error,
    mode,
    handleSubmit,
    handleKeyDown,
  };
}
