import phrases from '../../../shared/phrases.json';

export type LanguageCode = keyof typeof phrases;
export const LANGUAGES = (Object.keys(phrases) as LanguageCode[]).map(code => ({ code, ...phrases[code] }));
export const languageOf = (code: string) => LANGUAGES.find(l => l.code === code) ?? LANGUAGES[0];
export const COMMON_NOTES = Object.values(phrases['en-US'].notes);

/** Our codes are Twilio's; browsers and screen readers want standard ones. */
export const htmlLang = (code: string) =>
  ({ arb: 'ar', 'cmn-CN': 'zh-CN', 'yue-HK': 'zh-HK' })[code] ?? code;
export const textDir = (code: string) => (code === 'arb' ? 'rtl' : 'ltr');

export function sampleReminder(code: string): string {
  const l = languageOf(code);
  return [l.greeting, l.take.replace('{med}', 'Metformin'), l.notes.food].join(' ');
}
