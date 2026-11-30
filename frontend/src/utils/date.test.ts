import { describe, expect, it } from 'vitest';
import { formatDateTime } from './date';

describe('formatDateTime', () => {
  it('formats date with hour, minute, and second', () => {
    const formatted = formatDateTime(new Date(2026, 10, 30, 14, 5, 9));

    expect(formatted).toContain('30');
    expect(formatted).toMatch(/14/);
    expect(formatted).toMatch(/05/);
    expect(formatted).toMatch(/09/);
  });
});
