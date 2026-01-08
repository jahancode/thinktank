'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { useAuth } from '@/lib/hooks/useAuth';
import { BookOpen, Globe, Sparkles, TrendingUp } from 'lucide-react';
import { Button } from '@/components/ui/button';

export default function Home() {
  const router = useRouter();
  const { isAuthenticated, isLoading } = useAuth();

  // Smart redirect: authenticated users go to dashboard
  useEffect(() => {
    if (!isLoading && isAuthenticated) {
      router.push('/dashboard');
    }
  }, [isAuthenticated, isLoading, router]);

  // Show loading while checking auth
  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <div className="h-32 w-32 animate-spin rounded-full border-b-2 border-primary" />
      </div>
    );
  }

  // Don't show landing page if authenticated (will redirect)
  if (isAuthenticated) {
    return null;
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-cyan-50">
      {/* Header */}
      <header className="border-b bg-white/80 backdrop-blur-sm">
        <div className="container mx-auto flex h-16 items-center justify-between px-4">
          <div className="flex items-center gap-2">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary">
              <span className="text-xl font-bold text-white">ت</span>
            </div>
            <span className="text-xl font-bold text-gray-900">پلتفرم اندیشکده‌ها</span>
          </div>
          <div className="flex items-center gap-2">
            <Link href="/login">
              <Button variant="ghost">ورود</Button>
            </Link>
            <Link href="/register">
              <Button>ثبت‌نام رایگان</Button>
            </Link>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="container mx-auto px-4 py-20 text-center">
        <div className="mx-auto max-w-3xl">
          <h1 className="mb-6 text-5xl font-bold leading-tight text-gray-900 md:text-6xl">
            دسترسی به تحقیقات
            <span className="bg-gradient-to-r from-primary to-cyan-500 bg-clip-text text-transparent">
              {' '}
              اندیشکده‌های جهان
            </span>
          </h1>
          <p className="mb-8 text-xl text-gray-600">
            با ترجمه هوشمند فارسی، به جدیدترین تحلیل‌ها و تحقیقات بیش از ۲۶ اندیشکده معتبر
            بین‌المللی دسترسی داشته باشید
          </p>
          <div className="flex flex-col gap-4 sm:flex-row sm:justify-center">
            <Link href="/register">
              <Button size="lg" className="w-full sm:w-auto">
                شروع رایگان
              </Button>
            </Link>
            <Link href="/login">
              <Button size="lg" variant="outline" className="w-full sm:w-auto">
                ورود به حساب
              </Button>
            </Link>
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="container mx-auto px-4 py-20">
        <div className="grid gap-8 md:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-lg border bg-white p-6 shadow-sm">
            <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-lg bg-primary/10">
              <Globe className="h-6 w-6 text-primary" />
            </div>
            <h3 className="mb-2 text-xl font-bold">۲۶+ اندیشکده</h3>
            <p className="text-gray-600">
              دسترسی به منابع معتبر از آمریکا، اروپا و اسرائیل
            </p>
          </div>

          <div className="rounded-lg border bg-white p-6 shadow-sm">
            <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-lg bg-primary/10">
              <Sparkles className="h-6 w-6 text-primary" />
            </div>
            <h3 className="mb-2 text-xl font-bold">ترجمه هوشمند</h3>
            <p className="text-gray-600">
              ترجمه خودکار با هوش مصنوعی پیشرفته GPT-4o و Claude
            </p>
          </div>

          <div className="rounded-lg border bg-white p-6 shadow-sm">
            <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-lg bg-primary/10">
              <BookOpen className="h-6 w-6 text-primary" />
            </div>
            <h3 className="mb-2 text-xl font-bold">محتوای دوزبانه</h3>
            <p className="text-gray-600">
              مشاهده همزمان متن اصلی انگلیسی و ترجمه فارسی
            </p>
          </div>

          <div className="rounded-lg border bg-white p-6 shadow-sm">
            <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-lg bg-primary/10">
              <TrendingUp className="h-6 w-6 text-primary" />
            </div>
            <h3 className="mb-2 text-xl font-bold">فید شخصی‌سازی شده</h3>
            <p className="text-gray-600">
              محتوای متناسب با علایق و حوزه تخصصی شما
            </p>
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="border-t bg-white py-20">
        <div className="container mx-auto px-4 text-center">
          <h2 className="mb-4 text-3xl font-bold">همین حالا شروع کنید</h2>
          <p className="mb-8 text-xl text-gray-600">
            عضویت رایگان و دسترسی به هزاران تحقیق
          </p>
          <Link href="/register">
            <Button size="lg">ثبت‌نام رایگان</Button>
          </Link>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t bg-gray-50 py-8">
        <div className="container mx-auto px-4 text-center text-gray-600">
          <p>© ۱۴۰۳ پلتفرم هوشمند اندیشکده‌ها. تمامی حقوق محفوظ است.</p>
        </div>
      </footer>
    </div>
  );
}
