import { format as formatGregorian, parseISO, formatDistanceToNow } from 'date-fns';
import { format as formatJalali, getYear, getMonth, getDate } from 'date-fns-jalali';
import { faIR } from 'date-fns-jalali/locale';

/**
 * Convert English numbers to Persian
 */
export function convertToPersianNumbers(num: number | string): string {
  const persianDigits = ['۰', '۱', '۲', '۳', '۴', '۵', '۶', '۷', '۸', '۹'];
  return String(num).replace(/\d/g, (digit) => persianDigits[parseInt(digit)]);
}

/**
 * Convert Persian numbers to English
 */
export function convertToEnglishNumbers(num: string): string {
  const persianDigits = ['۰', '۱', '۲', '۳', '۴', '۵', '۶', '۷', '۸', '۹'];
  let result = num;
  persianDigits.forEach((persian, index) => {
    result = result.replace(new RegExp(persian, 'g'), String(index));
  });
  return result;
}

/**
 * Format date based on locale (Gregorian or Jalali)
 */
export function formatDate(
  date: string | Date,
  locale: 'en' | 'fa' = 'fa',
  formatStr: string = 'PPP'
): string {
  const dateObj = typeof date === 'string' ? parseISO(date) : date;

  if (locale === 'fa') {
    const formatted = formatJalali(dateObj, formatStr, { locale: faIR });
    return convertToPersianNumbers(formatted);
  }

  return formatGregorian(dateObj, formatStr);
}

/**
 * Convert Gregorian date to Jalali
 */
export function toJalaliDate(date: string | Date): {
  year: number;
  month: number;
  day: number;
} {
  const dateObj = typeof date === 'string' ? parseISO(date) : date;
  return {
    year: getYear(dateObj),
    month: getMonth(dateObj) + 1, // getMonth is 0-based
    day: getDate(dateObj),
  };
}

/**
 * Format relative time (e.g., "2 hours ago")
 */
export function formatRelative(date: string | Date, locale: 'en' | 'fa' = 'fa'): string {
  const dateObj = typeof date === 'string' ? parseISO(date) : date;
  const now = new Date();
  const diffMs = now.getTime() - dateObj.getTime();
  const diffMins = Math.floor(diffMs / 60000);
  const diffHours = Math.floor(diffMins / 60);
  const diffDays = Math.floor(diffHours / 24);

  if (locale === 'fa') {
    if (diffMins < 1) return 'همین الان';
    if (diffMins < 60) return `${convertToPersianNumbers(diffMins)} دقیقه پیش`;
    if (diffHours < 24) return `${convertToPersianNumbers(diffHours)} ساعت پیش`;
    if (diffDays < 7) return `${convertToPersianNumbers(diffDays)} روز پیش`;
    return formatDate(dateObj, 'fa', 'dd MMMM yyyy');
  }

  if (diffMins < 1) return 'just now';
  if (diffMins < 60) return `${diffMins} minutes ago`;
  if (diffHours < 24) return `${diffHours} hours ago`;
  if (diffDays < 7) return `${diffDays} days ago`;
  return formatDate(dateObj, 'en', 'MMM dd, yyyy');
}
