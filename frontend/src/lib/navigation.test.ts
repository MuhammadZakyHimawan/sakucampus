import { describe, expect, it } from 'vitest';
import { adminNavItems, findNavLabel, getNavGroups } from './navigation';

describe('navigation', () => {
  it('shows the admin group only for admin users', () => {
    expect(getNavGroups(false).some((group) => group.label === 'Admin')).toBe(false);

    const adminGroup = getNavGroups(true).find((group) => group.label === 'Admin');

    expect(adminGroup?.items.map((item) => item.label)).toEqual([
      'CMS Edukasi',
      'Monitoring AI',
      'Security Log',
    ]);
    expect(adminNavItems.map((item) => item.to)).toEqual([
      '/admin/cms',
      '/admin/ai-monitoring',
      '/admin/security-log',
    ]);
  });

  it('resolves labels for admin routes', () => {
    expect(findNavLabel('/admin/ai-monitoring')).toBe('Monitoring AI');
    expect(findNavLabel('/admin/security-log')).toBe('Security Log');
    expect(findNavLabel('/admin/cms')).toBe('CMS Edukasi');
  });
});
