/**
 * Detect if language is RTL
 */
export function isRTL(locale: string): boolean {
  const rtlLanguages = ['fa', 'ar', 'he', 'ur'];
  return rtlLanguages.includes(locale);
}

/**
 * Get text direction based on locale
 */
export function getDirection(locale: string): 'rtl' | 'ltr' {
  return isRTL(locale) ? 'rtl' : 'ltr';
}

/**
 * Get text alignment based on direction
 */
export function getTextAlign(dir: 'rtl' | 'ltr'): 'right' | 'left' {
  return dir === 'rtl' ? 'right' : 'left';
}

/**
 * Flip horizontal values for RTL
 * Example: 'left' -> 'right', 'ml-4' -> 'mr-4'
 */
export function flipHorizontal(value: string, dir: 'rtl' | 'ltr'): string {
  if (dir === 'ltr') return value;

  const replacements: Record<string, string> = {
    left: 'right',
    right: 'left',
    'ml-': 'mr-',
    'mr-': 'ml-',
    'pl-': 'pr-',
    'pr-': 'pl-',
    'rounded-l': 'rounded-r',
    'rounded-r': 'rounded-l',
  };

  let result = value;
  Object.entries(replacements).forEach(([key, replacement]) => {
    result = result.replace(new RegExp(key, 'g'), replacement);
  });

  return result;
}

/**
 * Create RTL-aware class names
 */
export function rtlClass(
  baseClass: string,
  rtlOverride?: string,
  dir: 'rtl' | 'ltr' = 'ltr'
): string {
  if (dir === 'rtl' && rtlOverride) {
    return rtlOverride;
  }
  return baseClass;
}
