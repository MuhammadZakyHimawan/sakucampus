import { apiRequest } from './api-client';
import type {
  AiMonitoringLogs,
  AiMonitoringSummary,
  AiOperation,
  AiSource,
  AiStatus,
  GeminiTestResult,
  SecurityEvent,
  SecurityLogs,
  SecurityStatus,
  SecuritySummary,
} from '@/types';

export interface AiLogFilter {
  days: number;
  source?: AiSource | 'all';
  status?: AiStatus | 'all';
  operation?: AiOperation | 'all';
  limit?: number;
  offset?: number;
}

export interface SecurityLogFilter {
  days: number;
  event?: SecurityEvent | 'all';
  status?: SecurityStatus | 'all';
  search?: string;
  limit?: number;
  offset?: number;
}

export function getAiMonitoringSummary(
  days: number,
  source?: AiSource | 'all',
): Promise<AiMonitoringSummary> {
  return apiRequest<AiMonitoringSummary>('/admin/ai/monitoring/summary', {
    params: { days, source: source === 'all' ? undefined : source },
  });
}

export function getAiMonitoringLogs(filter: AiLogFilter): Promise<AiMonitoringLogs> {
  return apiRequest<AiMonitoringLogs>('/admin/ai/monitoring/logs', {
    params: {
      days: filter.days,
      source: filter.source === 'all' ? undefined : filter.source,
      status: filter.status === 'all' ? undefined : filter.status,
      operation: filter.operation === 'all' ? undefined : filter.operation,
      limit: filter.limit ?? 50,
      offset: filter.offset ?? 0,
    },
  });
}

export function testGemini(prompt: string): Promise<GeminiTestResult> {
  return apiRequest<GeminiTestResult>('/admin/ai/gemini/test', {
    method: 'POST',
    body: { prompt: prompt.trim() },
  });
}

export function getSecuritySummary(days: number): Promise<SecuritySummary> {
  return apiRequest<SecuritySummary>('/admin/security/summary', {
    params: { days },
  });
}

export function getSecurityLogs(filter: SecurityLogFilter): Promise<SecurityLogs> {
  return apiRequest<SecurityLogs>('/admin/security/logs', {
    params: {
      days: filter.days,
      event: filter.event === 'all' ? undefined : filter.event,
      status: filter.status === 'all' ? undefined : filter.status,
      search: filter.search?.trim() || undefined,
      limit: filter.limit ?? 50,
      offset: filter.offset ?? 0,
    },
  });
}
