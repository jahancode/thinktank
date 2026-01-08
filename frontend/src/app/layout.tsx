import type { Metadata, Viewport } from 'next';
import { Inter } from 'next/font/google';
import localFont from 'next/font/local';
import { Providers } from './providers';
import './globals.css';

const inter = Inter({
  subsets: ['latin'],
  variable: '--font-inter',
  display: 'swap',
});

const vazir = localFont({
  src: [
    {
      path: '../../public/fonts/Vazirmatn-Regular.woff2',
      weight: '400',
      style: 'normal',
    },
    {
      path: '../../public/fonts/Vazirmatn-Medium.woff2',
      weight: '500',
      style: 'normal',
    },
    {
      path: '../../public/fonts/Vazirmatn-Bold.woff2',
      weight: '700',
      style: 'normal',
    },
  ],
  variable: '--font-vazir',
  display: 'swap',
});

export const metadata: Metadata = {
  title: 'پلتفرم هوشمند اندیشکده\u200Cها',
  description: 'دسترسی به جدیدترین تحقیقات اندیشکده\u200Cهای بین\u200Cالمللی با ترجمه هوشمند فارسی',
  keywords: ['اندیشکده', 'تحقیق', 'سیاست', 'ترجمه', 'تحلیل'],
  authors: [{ name: 'Think Tank Intelligence Platform' }],
};

export const viewport: Viewport = {
  width: 'device-width',
  initialScale: 1,
  themeColor: '#0ea5e9',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="fa" dir="rtl" suppressHydrationWarning>
      <body className={`${inter.variable} ${vazir.variable} font-vazir antialiased`}>
        <Providers>{children}</Providers>
      </body>
    </html>
  );
}
