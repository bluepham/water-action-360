import { useCallback, useEffect, useRef, useState } from 'react';

/**
 * 8 Anatomically Distinct Vietnamese Mouth Visemes
 * Covers all Vietnamese initial consonants (âm đầu), medial glides (âm đệm),
 * vowel nuclei (âm chính), and final codas (âm cuối -m/-p/-n/-t/-ng/-c/-o/-u/-i/-y).
 */
export type VietnameseViseme =
  | 'REST'       // Nghỉ / Ngắt câu: môi khép mỉm cười nhẹ tự nhiên
  | 'MBP'        // Âm hai môi mím kín: m, b, p & âm cuối -m, -p
  | 'FV'         // Âm môi-răng: ph, v, f (răng cửa trên chạm nhẹ môi dưới)
  | 'WIDE_A'     // Nguyên âm mở rộng hàm: a, ă, â, ai, ay, ao, au, ia, ua, ưa
  | 'ROUND_O'    // Nguyên âm tròn môi vừa: o, ô, ơ, oi, ôi, ơi
  | 'PUCKER_U'   // Nguyên âm chúm tròn nhỏ / khép môi vần -ông/-ung: u, ư, qu, uô, ươ, -ông, -ung, -oc
  | 'SPREAD_EI'  // Nguyên âm dẹt căng ngang khóe miệng: e, ê, i, y, iê, yê, anh, inh, ach, ich
  | 'DENTAL';    // Phụ âm đầu lưỡi - răng - vòm: đ, d, gi, t, th, n, l, s, x, ch, tr, r, c, k, kh, g, ng, nh, h

export const VISEME_LABELS_VI: Record<VietnameseViseme, string> = {
  REST: 'Nghỉ',
  MBP: 'M / B / P (Khép môi)',
  FV: 'PH / V (Môi - Răng)',
  WIDE_A: 'A / Ă / Â (Mở rộng)',
  ROUND_O: 'O / Ô / Ơ (Tròn môi)',
  PUCKER_U: 'U / Ư (Chúm môi)',
  SPREAD_EI: 'E / Ê / I (Căng ngang)',
  DENTAL: 'Đ / T / N / S (Đầu lưỡi)',
};

export interface VisemeKeyframe {
  startRatio: number;
  endRatio: number;
  viseme: VietnameseViseme;
  baseOpen: number;
  wordIndex: number;
}

export interface WordTimingSlot {
  wordIndex: number;
  displayWord: string;
  startRatio: number;
  endRatio: number;
  syllables: string[];
}

export interface UtteranceVisemeTimeline {
  words: WordTimingSlot[];
  keyframes: VisemeKeyframe[];
  totalWeight: number;
}

// Remove Vietnamese tone marks while preserving base vowel letters (ă, â, ê, ô, ơ, ư, đ)
const TONE_MAP: Record<string, string> = {
  à: 'a', á: 'a', ả: 'a', ã: 'a', ạ: 'a',
  ằ: 'ă', ắ: 'ă', ẳ: 'ă', ẵ: 'ă', ặ: 'ă',
  ầ: 'â', ấ: 'â', ẩ: 'â', ẫ: 'â', ậ: 'â',
  è: 'e', é: 'e', ẻ: 'e', ẽ: 'e', ẹ: 'e',
  ề: 'ê', ế: 'ê', ể: 'ê', ễ: 'ê', ệ: 'ê',
  ì: 'i', í: 'i', ỉ: 'i', ĩ: 'i', ị: 'i',
  ò: 'o', ó: 'o', ỏ: 'o', õ: 'o', ọ: 'o',
  ồ: 'ô', ố: 'ô', ổ: 'ô', ỗ: 'ô', ộ: 'ô',
  ờ: 'ơ', ớ: 'ơ', ở: 'ơ', ỡ: 'ơ', ợ: 'ơ',
  ù: 'u', ú: 'u', ủ: 'u', ũ: 'u', ụ: 'u',
  ừ: 'ư', ứ: 'ư', ử: 'ư', ữ: 'ư', ự: 'ư',
  ỳ: 'y', ý: 'y', ỷ: 'y', ỹ: 'y', ỵ: 'y',
};

export function stripVietnameseTones(input: string): string {
  let res = '';
  for (const ch of input.toLowerCase()) {
    res += TONE_MAP[ch] ?? ch;
  }
  return res;
}

const DIGIT_WORDS_VI = ['không', 'một', 'hai', 'ba', 'bốn', 'năm', 'sáu', 'bảy', 'tám', 'chín'];

function numberToVietnameseSyllables(numStr: string): string[] {
  const cleaned = numStr.replace(/\./g, '');
  const n = parseInt(cleaned, 10);
  if (Number.isNaN(n)) return ['số'];
  if (n < 10) return [DIGIT_WORDS_VI[n]];
  if (n === 10) return ['mười'];
  if (n < 20) return ['mười', n === 15 ? 'lăm' : DIGIT_WORDS_VI[n % 10]];
  if (n < 100) {
    const tens = Math.floor(n / 10);
    const ones = n % 10;
    if (ones === 0) return [DIGIT_WORDS_VI[tens], 'mươi'];
    if (ones === 1) return [DIGIT_WORDS_VI[tens], 'mươi', 'mốt'];
    if (ones === 5) return [DIGIT_WORDS_VI[tens], 'mươi', 'lăm'];
    return [DIGIT_WORDS_VI[tens], 'mươi', DIGIT_WORDS_VI[ones]];
  }
  if (n < 1000) {
    const hundreds = Math.floor(n / 100);
    const rem = n % 100;
    if (rem === 0) return [DIGIT_WORDS_VI[hundreds], 'trăm'];
    if (rem < 10) return [DIGIT_WORDS_VI[hundreds], 'trăm', 'lẻ', DIGIT_WORDS_VI[rem]];
    return [DIGIT_WORDS_VI[hundreds], 'trăm', ...numberToVietnameseSyllables(String(rem))];
  }
  if (n < 1000000) {
    const thousands = Math.floor(n / 1000);
    const rem = n % 1000;
    const head = [...numberToVietnameseSyllables(String(thousands)), 'nghìn'];
    if (rem === 0) return head;
    return [...head, ...numberToVietnameseSyllables(String(rem))];
  }
  return cleaned.split('').map((d) => DIGIT_WORDS_VI[Number(d)] || 'số');
}

const SPECIAL_TOKEN_MAP_VI: Record<string, string[]> = {
  cva: ['xi', 'vi', 'ê'],
  bot: ['bót'],
  'h₂o': ['hát', 'hai', 'ô'],
  h2o: ['hát', 'hai', 'ô'],
  'co₂': ['xê', 'ô', 'hai'],
  co2: ['xê', 'ô', 'hai'],
  'o₂': ['ô', 'xy'],
  o2: ['ô', 'xy'],
  'h⁺': ['hát', 'cộng'],
  ph: ['pê', 'hát'],
  do: ['đê', 'ô'],
  stem: ['sờ', 'tem'],
  ai: ['ê', 'ai'],
  qr: ['quy', 'a'],
  ipa: ['ai', 'pi', 'ê'],
  '3d': ['ba', 'đê'],
  pet: ['pê', 'e', 'tê'],
  pvc: ['pê', 'vê', 'xê'],
  'm²': ['mét', 'vuông'],
  m2: ['mét', 'vuông'],
  'm³': ['mét', 'khối'],
  ml: ['mi', 'li', 'lít'],
  mm: ['mi', 'li', 'mét'],
  cm: ['xen', 'ti', 'mét'],
  kg: ['ki', 'lô', 'gam'],
  'l/phút': ['lít', 'trên', 'phút'],
  'mg/l': ['mi', 'li', 'gam', 'trên', 'lít'],
  '°c': ['độ', 'xê'],
  '×': ['nhân'],
  '=': ['bằng'],
  '≈': ['xấp', 'xỉ'],
  '~': ['xấp', 'xỉ'],
  '%': ['phần', 'trăm'],
  ciede2000: ['đen', 'ta', 'e', 'hai', 'nghìn'],
  'δe00': ['đen', 'ta', 'e', 'hai', 'nghìn'],
  aerator: ['e', 'rây', 'tơ'],
  xylem: ['zai', 'lem'],
  phloem: ['phờ', 'lô', 'em'],
  stomata: ['sờ', 'tô', 'ma', 'ta'],
  nephron: ['nê', 'phờ', 'rôn'],
  homeostasis: ['hô', 'mê', 'ô', 'sờ', 'ta', 'xít'],
  kratky: ['cờ', 'rát', 'ki'],
  anthocyanin: ['an', 'thô', 'xi', 'a', 'nin'],
  'pass-360': ['pát', 'ba', 'sáu', 'mươi'],
  'first-flush': ['phớt', 'phờ', 'lớt'],
  diverter: ['đi', 'vơ', 'tơ'],
};

/**
 * Expands a single displayed token (e.g. "H₂O", "5.100", "35–45%", "nước!")
 * into the exact spoken Vietnamese (or English) syllables so word duration & viseme shapes
 * match VieNeu-TTS audio 1:1.
 */
export function expandWordToSpokenSyllables(rawToken: string, lang: 'vi' | 'en'): string[] {
  const trimmed = rawToken.replace(/^[("'“‘[\s]+|[)"'”’\].,!?;:…]+$/g, '');
  if (!trimmed) return [];
  const lower = trimmed.toLowerCase();

  if (lang === 'vi') {
    if (trimmed === 'pH') return ['pê', 'hát'];
    if (trimmed === 'DO') return ['đê', 'ô'];
    if (SPECIAL_TOKEN_MAP_VI[lower]) {
      return [...SPECIAL_TOKEN_MAP_VI[lower]];
    }
    // Range like 35–45% or 5.6–6.5
    const rangeMatch = lower.match(/^(\d+[.,]?\d*)[–-](\d+[.,]?\d*)(%?)$/);
    if (rangeMatch) {
      const a = expandWordToSpokenSyllables(rangeMatch[1], 'vi');
      const b = expandWordToSpokenSyllables(rangeMatch[2], 'vi');
      return rangeMatch[3] === '%' ? [...a, 'đến', ...b, 'phần', 'trăm'] : [...a, 'đến', ...b];
    }
    // Comparison like <7, =7, >7
    const cmpMatch = lower.match(/^([<>=~≈])(\d+[.,]?\d*)$/);
    if (cmpMatch) {
      const opWord =
        cmpMatch[1] === '<'
          ? ['nhỏ', 'hơn']
          : cmpMatch[1] === '>'
          ? ['lớn', 'hơn']
          : cmpMatch[1] === '='
          ? ['bằng']
          : ['xấp', 'xỉ'];
      return [...opWord, ...expandWordToSpokenSyllables(cmpMatch[2], 'vi')];
    }
    // Percentage like 70%
    const pctMatch = lower.match(/^~?(\d+[.,]?\d*)%$/);
    if (pctMatch) {
      const prefix = lower.startsWith('~') ? ['xấp', 'xỉ'] : [];
      return [...prefix, ...expandWordToSpokenSyllables(pctMatch[1], 'vi'), 'phần', 'trăm'];
    }
    // Thousands like 5.100 or 1.250
    if (/^\d+\.\d{3}$/.test(lower)) {
      return numberToVietnameseSyllables(lower);
    }
    // Decimal like 0.85 or 5,6
    const decMatch = lower.match(/^(\d+)[.,](\d+)$/);
    if (decMatch) {
      return [
        ...numberToVietnameseSyllables(decMatch[1]),
        'phẩy',
        ...numberToVietnameseSyllables(decMatch[2]),
      ];
    }
    if (/^\d+$/.test(lower)) {
      return numberToVietnameseSyllables(lower);
    }
    // Slash compound like thầy/cô or bồn/bể
    if (lower.includes('/')) {
      const parts = lower.split('/').filter(Boolean);
      const out: string[] = [];
      parts.forEach((p, idx) => {
        if (idx > 0) out.push('hoặc');
        out.push(...expandWordToSpokenSyllables(p, 'vi'));
      });
      return out;
    }
  }

  // English multi-syllable rough splitter or standard single Vietnamese syllable
  if (lang === 'en') {
    const vowelGroups = lower.match(/[aeiouy]+/g);
    if (!vowelGroups || vowelGroups.length <= 1) return [lower];
    // Split English word into approximate syllable chunks around vowel clusters
    const chunks = lower.match(/[^aeiouy]*[aeiouy]+(?:[^aeiouy](?![aeiouy]))?/g);
    return chunks && chunks.length > 0 ? chunks : [lower];
  }

  return [lower];
}

/**
 * Analyzes a single Vietnamese (or English) syllable into a sequence of
 * [Onset?, Medial?, Nucleus, Coda?] viseme phases with relative sub-weights & jaw openness!
 */
export function analyzeSyllableVisemes(
  rawSyllable: string
): Array<{ viseme: VietnameseViseme; share: number; open: number }> {
  const s = stripVietnameseTones(rawSyllable).replace(/[^a-zăâêôơưđ]/g, '');
  if (!s) return [{ viseme: 'REST', share: 1, open: 0 }];

  const phases: Array<{ viseme: VietnameseViseme; share: number; open: number }> = [];
  let rest = s;

  // 1. Detect Initial Onset (Âm đầu)
  const ONSETS: Array<[string, VietnameseViseme, number]> = [
    ['ngh', 'DENTAL', 0.28],
    ['ng', 'DENTAL', 0.28],
    ['nh', 'DENTAL', 0.26],
    ['ch', 'DENTAL', 0.25],
    ['tr', 'DENTAL', 0.26],
    ['th', 'DENTAL', 0.28],
    ['kh', 'DENTAL', 0.32],
    ['ph', 'FV', 0.14],
    ['gh', 'DENTAL', 0.3],
    ['gi', 'DENTAL', 0.24],
    ['qu', 'PUCKER_U', 0.34],
    ['m', 'MBP', 0.04],
    ['b', 'MBP', 0.05],
    ['p', 'MBP', 0.04],
    ['v', 'FV', 0.15],
    ['f', 'FV', 0.14],
    ['đ', 'DENTAL', 0.26],
    ['d', 'DENTAL', 0.24],
    ['t', 'DENTAL', 0.24],
    ['n', 'DENTAL', 0.25],
    ['l', 'DENTAL', 0.3],
    ['s', 'DENTAL', 0.22],
    ['x', 'DENTAL', 0.2],
    ['r', 'DENTAL', 0.28],
    ['c', 'DENTAL', 0.3],
    ['k', 'DENTAL', 0.3],
    ['g', 'DENTAL', 0.3],
    ['h', 'DENTAL', 0.34],
    ['z', 'DENTAL', 0.22],
    ['w', 'PUCKER_U', 0.32],
  ];

  for (const [prefix, vis, openVal] of ONSETS) {
    if (rest.startsWith(prefix) && rest.length > prefix.length) {
      phases.push({ viseme: vis, share: 0.22, open: openVal });
      rest = rest.slice(prefix.length);
      break;
    }
  }

  // 2. Detect Coda (Âm cuối) from end of rhyme
  let codaPhase: { viseme: VietnameseViseme; share: number; open: number } | null = null;
  if (rest.endsWith('m') || rest.endsWith('p')) {
    codaPhase = { viseme: 'MBP', share: 0.24, open: 0.04 };
    rest = rest.slice(0, -1);
  } else if (rest.endsWith('f') || rest.endsWith('v')) {
    codaPhase = { viseme: 'FV', share: 0.22, open: 0.14 };
    rest = rest.slice(0, -1);
  } else if (
    rest.endsWith('ong') ||
    rest.endsWith('ông') ||
    rest.endsWith('ung') ||
    rest.endsWith('oc') ||
    rest.endsWith('ôc') ||
    rest.endsWith('uc')
  ) {
    // Authentic Vietnamese labiovelar closure (-ông, -ong, -ung, -ôc, -oc, -uc)
    codaPhase = { viseme: 'PUCKER_U', share: 0.24, open: 0.26 };
    rest = rest.endsWith('ng') ? rest.slice(0, -2) : rest.slice(0, -1);
  } else if (rest.endsWith('nh') || rest.endsWith('ch')) {
    codaPhase = { viseme: 'SPREAD_EI', share: 0.22, open: 0.32 };
    rest = rest.slice(0, -2);
  } else if (rest.endsWith('ng')) {
    codaPhase = { viseme: 'DENTAL', share: 0.2, open: 0.3 };
    rest = rest.slice(0, -2);
  } else if (rest.endsWith('n') || rest.endsWith('t') || rest.endsWith('c') || rest.endsWith('l') || rest.endsWith('s')) {
    codaPhase = { viseme: 'DENTAL', share: 0.21, open: 0.24 };
    rest = rest.slice(0, -1);
  } else if (rest.length >= 2 && (rest.endsWith('o') || rest.endsWith('u'))) {
    // Diphthong off-glide like ao, au, âu, êu, iu, ưu -> rounds/puckers at end!
    codaPhase = { viseme: 'PUCKER_U', share: 0.24, open: 0.34 };
    rest = rest.slice(0, -1);
  } else if (rest.length >= 2 && (rest.endsWith('i') || rest.endsWith('y'))) {
    // Diphthong off-glide like ai, ay, ây, oi, ôi, ơi, ui, ưi -> spreads horizontally at end!
    codaPhase = { viseme: 'SPREAD_EI', share: 0.24, open: 0.42 };
    rest = rest.slice(0, -1);
  }

  // 3. Detect Medial Glide (Âm đệm: oa, oe, uê, uy, oă, uâ)
  if (
    rest.length >= 2 &&
    (rest.startsWith('oa') ||
      rest.startsWith('oă') ||
      rest.startsWith('oe') ||
      rest.startsWith('uâ') ||
      rest.startsWith('uê') ||
      rest.startsWith('uy'))
  ) {
    phases.push({ viseme: 'PUCKER_U', share: 0.16, open: 0.34 });
    rest = rest.slice(1);
  }

  // 4. Vowel Nucleus (Âm chính — main open mouth shape of syllable)
  let nucleusViseme: VietnameseViseme = 'WIDE_A';
  let nucleusOpen = 0.85;

  if (rest.includes('ia') || rest.includes('iê') || rest.includes('yê')) {
    // Opening diphthong iê/ia: starts spread E/I then opens wider
    phases.push({ viseme: 'SPREAD_EI', share: 0.24, open: 0.52 });
    nucleusViseme = rest.includes('ia') ? 'WIDE_A' : 'SPREAD_EI';
    nucleusOpen = rest.includes('ia') ? 0.82 : 0.64;
  } else if (rest.includes('ua') || rest.includes('uô')) {
    phases.push({ viseme: 'PUCKER_U', share: 0.24, open: 0.36 });
    nucleusViseme = rest.includes('ua') ? 'WIDE_A' : 'ROUND_O';
    nucleusOpen = rest.includes('ua') ? 0.8 : 0.68;
  } else if (rest.includes('ưa') || rest.includes('ươ')) {
    phases.push({ viseme: 'PUCKER_U', share: 0.22, open: 0.38 });
    nucleusViseme = rest.includes('ưa') ? 'WIDE_A' : 'ROUND_O';
    nucleusOpen = rest.includes('ưa') ? 0.78 : 0.66;
  } else if (rest.includes('a') || rest.includes('ă') || rest.includes('â')) {
    nucleusViseme = 'WIDE_A';
    nucleusOpen = rest.includes('a') ? 0.94 : 0.8;
  } else if (rest.includes('o') || rest.includes('ô') || rest.includes('ơ')) {
    nucleusViseme = 'ROUND_O';
    nucleusOpen = rest.includes('o') ? 0.82 : 0.72;
  } else if (rest.includes('u') || rest.includes('ư')) {
    nucleusViseme = 'PUCKER_U';
    nucleusOpen = 0.42;
  } else if (rest.includes('e') || rest.includes('ê') || rest.includes('i') || rest.includes('y')) {
    nucleusViseme = 'SPREAD_EI';
    nucleusOpen = rest.includes('e') ? 0.68 : 0.52;
  } else {
    nucleusViseme = 'DENTAL';
    nucleusOpen = 0.35;
  }

  const usedShare = phases.reduce((acc, p) => acc + p.share, 0) + (codaPhase ? codaPhase.share : 0);
  phases.push({
    viseme: nucleusViseme,
    share: Math.max(0.32, 1 - usedShare),
    open: nucleusOpen,
  });

  if (codaPhase) {
    phases.push(codaPhase);
  }

  // Normalize shares to sum to 1.0
  const sum = phases.reduce((acc, p) => acc + p.share, 0) || 1;
  return phases.map((p) => ({ ...p, share: p.share / sum }));
}

/**
 * Builds a complete, punctuation-aware Vietnamese/English viseme & karaoke word timeline.
 */
export function buildUtteranceVisemeTimeline(
  text: string,
  lang: 'vi' | 'en' = 'vi'
): UtteranceVisemeTimeline {
  const rawWords = text.trim().split(/\s+/).filter(Boolean);
  if (rawWords.length === 0) {
    return { words: [], keyframes: [], totalWeight: 1 };
  }

  interface TempKeyframe {
    startW: number;
    endW: number;
    viseme: VietnameseViseme;
    baseOpen: number;
    wordIndex: number;
  }

  const tempWords: Array<{
    wordIndex: number;
    displayWord: string;
    startW: number;
    endW: number;
    syllables: string[];
  }> = [];
  const tempKeyframes: TempKeyframe[] = [];
  let cursor = 0;

  rawWords.forEach((token, wordIdx) => {
    const syllables = expandWordToSpokenSyllables(token, lang);
    const wordStart = cursor;

    if (syllables.length === 0) {
      // Pure punctuation token like "–"
      tempKeyframes.push({
        startW: cursor,
        endW: cursor + 0.35,
        viseme: 'REST',
        baseOpen: 0,
        wordIndex: wordIdx,
      });
      cursor += 0.35;
      tempWords.push({
        wordIndex: wordIdx,
        displayWord: token,
        startW: wordStart,
        endW: cursor,
        syllables: [],
      });
      return;
    }

    syllables.forEach((syl) => {
      const sylWeight = Math.max(0.85, Math.min(1.35, 0.78 + syl.length * 0.09));
      const phases = analyzeSyllableVisemes(syl);
      let localCursor = cursor;
      phases.forEach((ph) => {
        const segW = sylWeight * ph.share;
        tempKeyframes.push({
          startW: localCursor,
          endW: localCursor + segW,
          viseme: ph.viseme,
          baseOpen: ph.open,
          wordIndex: wordIdx,
        });
        localCursor += segW;
      });
      cursor += sylWeight;
    });

    const wordEnd = cursor;
    tempWords.push({
      wordIndex: wordIdx,
      displayWord: token,
      startW: wordStart,
      endW: wordEnd,
      syllables,
    });

    // Natural breath/prosody pause after punctuation so visemes close cleanly on commas & periods!
    if (/[.!?…]+["'”’)]*$/.test(token)) {
      const pauseW = 0.85;
      tempKeyframes.push({
        startW: cursor,
        endW: cursor + pauseW,
        viseme: 'REST',
        baseOpen: 0,
        wordIndex: wordIdx,
      });
      cursor += pauseW;
    } else if (/[,;:–—]+["'”’)]*$/.test(token)) {
      const pauseW = 0.45;
      tempKeyframes.push({
        startW: cursor,
        endW: cursor + pauseW,
        viseme: 'REST',
        baseOpen: 0,
        wordIndex: wordIdx,
      });
      cursor += pauseW;
    }
  });

  const totalWeight = Math.max(0.01, cursor);
  return {
    totalWeight,
    words: tempWords.map((w) => ({
      wordIndex: w.wordIndex,
      displayWord: w.displayWord,
      startRatio: w.startW / totalWeight,
      endRatio: w.endW / totalWeight,
      syllables: w.syllables,
    })),
    keyframes: tempKeyframes.map((k) => ({
      startRatio: k.startW / totalWeight,
      endRatio: k.endW / totalWeight,
      viseme: k.viseme,
      baseOpen: k.baseOpen,
      wordIndex: k.wordIndex,
    })),
  };
}

// Shared TTS Audio Blob Cache so replaying or pre-fetching film scenes is instant (0ms lag!)
const ttsBlobUrlCache = new Map<string, Promise<string>>();

export function prefetchTtsAudioUrl(text: string, voice: string, lang: 'vi' | 'en'): Promise<string> {
  const key = `${lang}|${voice}|${text.trim()}`;
  const existing = ttsBlobUrlCache.get(key);
  if (existing) return existing;

  const req = fetch('/v1/audio/speech', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ model: 'vieneu-v3-turbo', input: text, voice, lang }),
  }).then(async (resp) => {
    if (!resp.ok) throw new Error(`TTS HTTP ${resp.status}`);
    const blob = await resp.blob();
    return URL.createObjectURL(blob);
  });

  req.catch(() => {
    ttsBlobUrlCache.delete(key);
  });

  ttsBlobUrlCache.set(key, req);
  return req;
}

export interface LiveLipSyncState {
  isPlaying: boolean;
  isLoading: boolean;
  autoplayMuted?: boolean;
  viseme: VietnameseViseme;
  mouthOpenness: number; // 0..1
  rmsVolume: number;     // 0..1 live Web Audio waveform energy
  activeWordIndex: number;
  progressRatio: number; // 0..1
  currentTimeSec: number;
  durationSec: number;
  timeline: UtteranceVisemeTimeline | null;
}

/**
 * 60 FPS Web Audio + Vietnamese Viseme Synchronized Speech Player Hook.
 * Locks lip-sync mouth shapes, word-by-word karaoke highlighting, and video scene progress
 * directly to the real HTMLAudioElement currentTime/duration & live Web Audio AnalyserNode waveform,
 * with viseme hold stabilization (85ms) for graceful, non-jittery articulation and automatic
 * visual-timeline fallback if browser autoplay policy blocks ungestured audio on initial page load.
 */
export function useSyncedSpeechPlayer() {
  const [state, setState] = useState<LiveLipSyncState>({
    isPlaying: false,
    isLoading: false,
    autoplayMuted: false,
    viseme: 'REST',
    mouthOpenness: 0,
    rmsVolume: 0,
    activeWordIndex: -1,
    progressRatio: 0,
    currentTimeSec: 0,
    durationSec: 0,
    timeline: null,
  });

  const audioElRef = useRef<HTMLAudioElement | null>(null);
  const audioCtxRef = useRef<AudioContext | null>(null);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const sourceConnectedRef = useRef<boolean>(false);
  const rafRef = useRef<number>(0);
  const playTokenRef = useRef<number>(0);
  const smoothedOpenRef = useRef<number>(0);
  const heldVisemeRef = useRef<VietnameseViseme>('REST');
  const lastVisemeSwitchMsRef = useRef<number>(0);
  const timelineRef = useRef<UtteranceVisemeTimeline | null>(null);

  const ensureAudioGraph = useCallback(() => {
    if (!audioElRef.current) {
      const el = new Audio();
      el.crossOrigin = 'anonymous';
      el.preload = 'auto';
      audioElRef.current = el;
    }
    const AudioCtx = window.AudioContext || (window as any).webkitAudioContext;
    if (AudioCtx && !audioCtxRef.current) {
      try {
        const ctx = new AudioCtx();
        const analyser = ctx.createAnalyser();
        analyser.fftSize = 256;
        analyser.smoothingTimeConstant = 0.5;
        const src = ctx.createMediaElementSource(audioElRef.current);
        src.connect(analyser);
        analyser.connect(ctx.destination);
        audioCtxRef.current = ctx;
        analyserRef.current = analyser;
        sourceConnectedRef.current = true;
      } catch {
        // Fallback smoothly to pure timeline clock if AudioContext is restricted
      }
    }
    if (audioCtxRef.current && audioCtxRef.current.state === 'suspended') {
      audioCtxRef.current.resume().catch(() => {});
    }
    return audioElRef.current;
  }, []);

  const stop = useCallback(() => {
    playTokenRef.current += 1;
    if (rafRef.current) {
      cancelAnimationFrame(rafRef.current);
      rafRef.current = 0;
    }
    if (audioElRef.current) {
      audioElRef.current.pause();
      audioElRef.current.currentTime = 0;
    }
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    smoothedOpenRef.current = 0;
    setState((prev) => ({
      ...prev,
      isPlaying: false,
      isLoading: false,
      viseme: 'REST',
      mouthOpenness: 0,
      rmsVolume: 0,
      activeWordIndex: -1,
    }));
  }, []);

  useEffect(() => {
    return () => {
      playTokenRef.current += 1;
      if (rafRef.current) cancelAnimationFrame(rafRef.current);
      if (audioElRef.current) audioElRef.current.pause();
    };
  }, []);

  const runVisualTimelineLoop = useCallback(
    (
      token: number,
      tl: UtteranceVisemeTimeline,
      durationSec: number,
      autoplayMuted: boolean,
      onFrameProgress?: (ratio: number, currentSec: number, durationSec: number) => void
    ): Promise<boolean> => {
      return new Promise<boolean>((resolve) => {
        const startMs = performance.now();
        heldVisemeRef.current = 'REST';
        lastVisemeSwitchMsRef.current = startMs;

        const step = () => {
          if (token !== playTokenRef.current) {
            resolve(false);
            return;
          }
          const now = performance.now();
          const elapsedSec = (now - startMs) / 1000;
          const ratio = Math.max(0, Math.min(1, elapsedSec / durationSec));

          let rawViseme: VietnameseViseme = 'REST';
          let targetOpen = 0;
          let wordIdx = -1;

          for (let i = 0; i < tl.words.length; i++) {
            const w = tl.words[i];
            if (ratio >= w.startRatio && ratio <= w.endRatio + 0.008) {
              wordIdx = w.wordIndex;
              break;
            }
          }
          for (let k = 0; k < tl.keyframes.length; k++) {
            const kf = tl.keyframes[k];
            if (ratio >= kf.startRatio && ratio <= kf.endRatio) {
              rawViseme = kf.viseme;
              targetOpen = kf.baseOpen * 0.85;
              break;
            }
          }

          if (rawViseme !== heldVisemeRef.current && (now - lastVisemeSwitchMsRef.current >= 85 || rawViseme === 'REST')) {
            heldVisemeRef.current = rawViseme;
            lastVisemeSwitchMsRef.current = now;
          }

          const prevOpen = smoothedOpenRef.current;
          const nextOpen = prevOpen + (targetOpen - prevOpen) * 0.25;
          smoothedOpenRef.current = nextOpen;

          if (onFrameProgress) onFrameProgress(ratio, elapsedSec, durationSec);

          setState({
            isPlaying: true,
            isLoading: false,
            autoplayMuted,
            viseme: heldVisemeRef.current,
            mouthOpenness: nextOpen,
            rmsVolume: nextOpen * 0.55,
            activeWordIndex: wordIdx,
            progressRatio: ratio,
            currentTimeSec: elapsedSec,
            durationSec,
            timeline: tl,
          });

          if (ratio >= 1) {
            smoothedOpenRef.current = 0;
            heldVisemeRef.current = 'REST';
            setState((prev) => ({
              ...prev,
              isPlaying: false,
              viseme: 'REST',
              mouthOpenness: 0,
              rmsVolume: 0,
              activeWordIndex: -1,
              progressRatio: 1,
            }));
            resolve(true);
            return;
          }
          rafRef.current = requestAnimationFrame(step);
        };

        rafRef.current = requestAnimationFrame(step);
      });
    },
    []
  );

  const speakSynced = useCallback(
    async (opts: {
      text: string;
      voice: string;
      lang: 'vi' | 'en';
      playbackRate?: number;
      visualOnly?: boolean;
      fallbackToVisualOnBlock?: boolean;
      visualDurationSec?: number;
      onFrameProgress?: (ratio: number, currentSec: number, durationSec: number) => void;
    }): Promise<boolean> => {
      const token = ++playTokenRef.current;
      if (rafRef.current) {
        cancelAnimationFrame(rafRef.current);
        rafRef.current = 0;
      }
      if (audioElRef.current) {
        audioElRef.current.pause();
      }

      const timeline = buildUtteranceVisemeTimeline(opts.text, opts.lang);
      timelineRef.current = timeline;
      heldVisemeRef.current = 'REST';
      lastVisemeSwitchMsRef.current = performance.now();

      if (opts.visualOnly) {
        const estDur = opts.visualDurationSec || Math.max(4.5, Math.min(9.0, timeline.words.length * 0.36));
        return await runVisualTimelineLoop(token, timeline, estDur, false, opts.onFrameProgress);
      }

      setState({
        isPlaying: false,
        isLoading: true,
        autoplayMuted: false,
        viseme: 'REST',
        mouthOpenness: 0,
        rmsVolume: 0,
        activeWordIndex: -1,
        progressRatio: 0,
        currentTimeSec: 0,
        durationSec: 0,
        timeline,
      });

      try {
        const audio = ensureAudioGraph();
        const blobUrl = await prefetchTtsAudioUrl(opts.text, opts.voice, opts.lang);
        if (token !== playTokenRef.current) return false;

        audio.src = blobUrl;
        audio.playbackRate = opts.playbackRate || 1.0;

        await new Promise<void>((resolve, reject) => {
          const onLoaded = () => {
            audio.removeEventListener('loadedmetadata', onLoaded);
            resolve();
          };
          const onErr = () => {
            audio.removeEventListener('error', onErr);
            reject(new Error('Audio load error'));
          };
          if (audio.readyState >= 1 && Number.isFinite(audio.duration) && audio.duration > 0) {
            resolve();
          } else {
            audio.addEventListener('loadedmetadata', onLoaded, { once: true });
            audio.addEventListener('error', onErr, { once: true });
          }
        });

        if (token !== playTokenRef.current) return false;

        const timeBuf = new Uint8Array(analyserRef.current ? analyserRef.current.fftSize : 128);
        const freqBuf = new Uint8Array(analyserRef.current ? analyserRef.current.frequencyBinCount : 64);

        const tickFrame = () => {
          if (token !== playTokenRef.current) return;
          const el = audioElRef.current;
          if (!el || el.paused || el.ended) return;

          const dur = Number.isFinite(el.duration) && el.duration > 0 ? el.duration : 2.5;
          const cur = el.currentTime;
          const rawRatio = Math.max(0, Math.min(1, cur / dur));
          // Compensate ~45ms leading & ~95ms trailing neural TTS silence margin for crisp phoneme alignment
          const leadPad = Math.min(0.045, dur * 0.03);
          const tailPad = Math.min(0.095, dur * 0.05);
          const speechSpan = Math.max(0.15, dur - leadPad - tailPad);
          const speechRatio = Math.max(0, Math.min(1, (cur - leadPad) / speechSpan));

          // Compute live RMS amplitude & spectral balance from Web Audio API AnalyserNode
          let rms = 0.22;
          let highSibilantBoost = false;
          if (analyserRef.current && sourceConnectedRef.current) {
            analyserRef.current.getByteTimeDomainData(timeBuf);
            let sumSq = 0;
            for (let i = 0; i < timeBuf.length; i++) {
              const norm = (timeBuf[i] - 128) / 128;
              sumSq += norm * norm;
            }
            rms = Math.sqrt(sumSq / timeBuf.length);

            analyserRef.current.getByteFrequencyData(freqBuf);
            let lowSum = 1;
            let highSum = 0;
            for (let b = 2; b < 14 && b < freqBuf.length; b++) lowSum += freqBuf[b];
            for (let b = 24; b < 52 && b < freqBuf.length; b++) highSum += freqBuf[b];
            highSibilantBoost = rms > 0.018 && highSum / lowSum > 1.25;
          }

          const tl = timelineRef.current;
          let targetViseme: VietnameseViseme = 'REST';
          let targetOpen = 0;
          let wordIdx = -1;

          if (tl && tl.keyframes.length > 0) {
            // Find active word for karaoke highlight
            for (let i = 0; i < tl.words.length; i++) {
              const w = tl.words[i];
              if (speechRatio >= w.startRatio && speechRatio <= w.endRatio + 0.008) {
                wordIdx = w.wordIndex;
                break;
              }
            }
            if (wordIdx === -1 && speechRatio > 0) {
              // During brief punctuation pause right after a word, keep highlighting that word
              for (let i = tl.words.length - 1; i >= 0; i--) {
                if (speechRatio >= tl.words[i].startRatio) {
                  wordIdx = tl.words[i].wordIndex;
                  break;
                }
              }
            }

            // Find active viseme keyframe
            for (let k = 0; k < tl.keyframes.length; k++) {
              const kf = tl.keyframes[k];
              if (speechRatio >= kf.startRatio && speechRatio <= kf.endRatio) {
                targetViseme = kf.viseme;
                targetOpen = kf.baseOpen;
                break;
              }
            }
          }

          // Fuse phonological viseme with real acoustic silence/energy detection!
          if (rms < 0.011 || cur < leadPad * 0.6 || cur > dur - tailPad * 0.5) {
            // Genuine silence / breath pause in the audio waveform -> close mouth naturally!
            if (targetViseme !== 'MBP') {
              targetViseme = 'REST';
            }
            targetOpen = 0;
          } else {
            const energyScale = Math.min(1.38, 0.52 + rms * 4.8);
            targetOpen = Math.max(0.05, Math.min(1.0, targetOpen * energyScale));
            if (highSibilantBoost && (targetViseme === 'WIDE_A' || targetViseme === 'ROUND_O') && targetOpen < 0.45) {
              targetViseme = 'DENTAL';
            }
          }

          // Stabilize viseme holds (~85ms minimum hold) so mouth articulates smoothly without 60Hz jitter!
          const nowMs = performance.now();
          if (
            targetViseme !== heldVisemeRef.current &&
            (nowMs - lastVisemeSwitchMsRef.current >= 85 ||
              cur > dur - tailPad * 0.5 ||
              (targetViseme === 'MBP' && nowMs - lastVisemeSwitchMsRef.current >= 55))
          ) {
            heldVisemeRef.current = targetViseme;
            lastVisemeSwitchMsRef.current = nowMs;
          }

          // Smooth jaw openness attack/release so mouth transitions fluidly & gracefully
          const prevOpen = smoothedOpenRef.current;
          const alpha = targetOpen > prevOpen ? 0.3 : 0.22;
          const nextOpen = prevOpen + (targetOpen - prevOpen) * alpha;
          smoothedOpenRef.current = nextOpen;

          if (opts.onFrameProgress) {
            opts.onFrameProgress(rawRatio, cur, dur);
          }

          setState({
            isPlaying: true,
            isLoading: false,
            autoplayMuted: false,
            viseme: heldVisemeRef.current,
            mouthOpenness: nextOpen,
            rmsVolume: Math.min(1, rms * 3.2),
            activeWordIndex: wordIdx,
            progressRatio: rawRatio,
            currentTimeSec: cur,
            durationSec: dur,
            timeline: tl,
          });

          rafRef.current = requestAnimationFrame(tickFrame);
        };

        return await new Promise<boolean>((resolve) => {
          const finish = (completed: boolean) => {
            if (rafRef.current) {
              cancelAnimationFrame(rafRef.current);
              rafRef.current = 0;
            }
            smoothedOpenRef.current = 0;
            heldVisemeRef.current = 'REST';
            if (token === playTokenRef.current) {
              setState((prev) => ({
                ...prev,
                isPlaying: false,
                isLoading: false,
                viseme: 'REST',
                mouthOpenness: 0,
                rmsVolume: 0,
                activeWordIndex: completed ? -1 : prev.activeWordIndex,
                progressRatio: completed ? 1 : prev.progressRatio,
              }));
            }
            resolve(completed);
          };

          audio.onended = () => finish(true);
          audio.onerror = () => finish(false);
          audio
            .play()
            .then(() => {
              rafRef.current = requestAnimationFrame(tickFrame);
            })
            .catch(() => {
              // If browser blocked ungestured audio on initial page load, seamlessly run visual timeline so video keeps playing!
              if (opts.fallbackToVisualOnBlock && token === playTokenRef.current) {
                const fallbackDur =
                  Number.isFinite(audio.duration) && audio.duration > 0.4
                    ? audio.duration
                    : opts.visualDurationSec || 6.0;
                runVisualTimelineLoop(token, timeline, fallbackDur, true, opts.onFrameProgress).then(resolve);
              } else {
                finish(false);
              }
            });
        });
      } catch {
        if (opts.fallbackToVisualOnBlock && token === playTokenRef.current) {
          const estDur = opts.visualDurationSec || Math.max(5.0, timeline.words.length * 0.36);
          return await runVisualTimelineLoop(token, timeline, estDur, true, opts.onFrameProgress);
        }
        if (token === playTokenRef.current) {
          setState((prev) => ({
            ...prev,
            isPlaying: false,
            isLoading: false,
            viseme: 'REST',
            mouthOpenness: 0,
            rmsVolume: 0,
          }));
        }
        return false;
      }
    },
    [ensureAudioGraph, runVisualTimelineLoop]
  );

  return {
    lipSync: state,
    speakSynced,
    stopSynced: stop,
  };
}
