import { describe, expect, it } from 'vitest';
import {
  analyzeSyllableVisemes,
  buildUtteranceVisemeTimeline,
  expandWordToSpokenSyllables,
} from '../features/cva-bot/vietnameseVisemes';

describe('Vietnamese 8-Viseme Lip-Sync & Scientific Phonetic Engine', () => {
  it('expands scientific symbols, numbers, ranges, and biology terms into exact Vietnamese syllables', () => {
    expect(expandWordToSpokenSyllables('H₂O', 'vi')).toEqual(['hát', 'hai', 'ô']);
    expect(expandWordToSpokenSyllables('m²', 'vi')).toEqual(['mét', 'vuông']);
    expect(expandWordToSpokenSyllables('200', 'vi')).toEqual(['hai', 'trăm']);
    expect(expandWordToSpokenSyllables('5.100', 'vi')).toEqual(['năm', 'nghìn', 'một', 'trăm']);
    expect(expandWordToSpokenSyllables('35–45%', 'vi')).toEqual([
      'ba',
      'mươi',
      'lăm',
      'đến',
      'bốn',
      'mươi',
      'lăm',
      'phần',
      'trăm',
    ]);
    expect(expandWordToSpokenSyllables('(Xylem)', 'vi')).toEqual(['zai', 'lem']);
  });

  it('produces all distinct Vietnamese mouth visemes (MBP, FV, WIDE_A, ROUND_O, PUCKER_U, SPREAD_EI, DENTAL)', () => {
    // "mình": m (MBP) -> i (SPREAD_EI) -> nh (SPREAD_EI)
    const minh = analyzeSyllableVisemes('mình');
    expect(minh[0].viseme).toBe('MBP');
    expect(minh.some((p) => p.viseme === 'SPREAD_EI')).toBe(true);

    // "phòng": ph (FV) -> o (ROUND_O) -> -ong labiovelar closure (PUCKER_U)
    const phong = analyzeSyllableVisemes('phòng');
    expect(phong[0].viseme).toBe('FV');
    expect(phong.some((p) => p.viseme === 'ROUND_O')).toBe(true);
    expect(phong[phong.length - 1].viseme).toBe('PUCKER_U');

    // "kiệm": k (DENTAL) -> iê (SPREAD_EI) -> -m bilabial closure (MBP)
    const kiem = analyzeSyllableVisemes('kiệm');
    expect(kiem[0].viseme).toBe('DENTAL');
    expect(kiem[kiem.length - 1].viseme).toBe('MBP');

    // "khám": kh (DENTAL) -> a (WIDE_A) -> -m (MBP)
    const kham = analyzeSyllableVisemes('khám');
    expect(kham.some((p) => p.viseme === 'WIDE_A')).toBe(true);
    expect(kham[kham.length - 1].viseme).toBe('MBP');

    // "mưa": m (MBP) -> ư (PUCKER_U) -> a (WIDE_A)
    const mua = analyzeSyllableVisemes('mưa');
    expect(mua[0].viseme).toBe('MBP');
    expect(mua.some((p) => p.viseme === 'PUCKER_U')).toBe(true);
    expect(mua.some((p) => p.viseme === 'WIDE_A')).toBe(true);
  });

  it('builds monotonic normalized karaoke word & viseme timelines with REST pauses on punctuation', () => {
    const tl = buildUtteranceVisemeTimeline('Chào các bạn! Mình yêu H₂O, bảo vệ dòng sông.', 'vi');
    expect(tl.words.length).toBe(10);
    expect(tl.keyframes.some((k) => k.viseme === 'REST')).toBe(true);
    expect(tl.keyframes[0].startRatio).toBeCloseTo(0, 4);
    expect(tl.keyframes[tl.keyframes.length - 1].endRatio).toBeCloseTo(1, 4);
  });
});
