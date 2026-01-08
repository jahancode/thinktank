import { convertToPersianNumbers } from './date';

/**
 * Format numbers with thousand separators
 */
export function formatNumber(num: number, locale: 'en' | 'fa' = 'fa'): string {
  const formatted = new Intl.NumberFormat(locale === 'fa' ? 'fa-IR' : 'en-US').format(num);
  return formatted;
}

/**
 * Format duration in minutes to readable string
 */
export function formatReadTime(minutes: number, locale: 'en' | 'fa' = 'fa'): string {
  if (locale === 'fa') {
    return `${convertToPersianNumbers(minutes)} دقیقه مطالعه`;
  }
  return `${minutes} min read`;
}

/**
 * Format file size
 */
export function formatFileSize(bytes: number, locale: 'en' | 'fa' = 'fa'): string {
  const units = locale === 'fa' ? ['بایت', 'کیلوبایت', 'مگابایت', 'گیگابایت'] : ['B', 'KB', 'MB', 'GB'];

  let size = bytes;
  let unitIndex = 0;

  while (size >= 1024 && unitIndex < units.length - 1) {
    size /= 1024;
    unitIndex++;
  }

  const formatted = size.toFixed(1);
  return locale === 'fa'
    ? `${convertToPersianNumbers(formatted)} ${units[unitIndex]}`
    : `${formatted} ${units[unitIndex]}`;
}
