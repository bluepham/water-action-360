import { describe, expect, it } from 'vitest';
import i18n from '../locales/i18n';

describe('WATER ACTION 360 Bilingual & Core Frontend Integrity', () => {
  it('synchronizes Vietnamese and English scientific navigation terms accurately', async () => {
    await i18n.changeLanguage('vi');
    expect(i18n.t('nav.greenMap')).toBe('Bản đồ xanh');
    expect(i18n.t('nav.aiLab')).toBe('Phòng thí nghiệm AI');
    expect(i18n.t('brand.slogan')).toContain('Hành động thật');

    await i18n.changeLanguage('en');
    expect(i18n.t('nav.greenMap')).toBe('Green Map');
    expect(i18n.t('nav.aiLab')).toBe('AI Water Laboratory');
    expect(i18n.t('nav.waterBank')).toBe('Water Drop Bank');
    await i18n.changeLanguage('vi');
  });
});
