'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import Link from 'next/link';
import { useAuth } from '@/lib/hooks/useAuth';
import {
  LayoutDashboard,
  Globe,
  Users,
  DollarSign,
  ArrowRight,
  Bot,
  Languages,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils/cn';

const adminNav = [
  { href: "/admin/spending", label: "Spending", icon: DollarSign },
  { href: "/admin/users", label: "Users", icon: Users },
  { href: "/admin/sources", label: "Sources", icon: Globe },
  { href: '/admin', label: 'Dashboard', icon: LayoutDashboard },
  { href: '/admin/crawlers', label: 'Crawlers', icon: Globe },
  { href: '/admin/translations', label: 'Translations', icon: Languages },
  { href: '/admin/models', label: 'Models', icon: Bot },
];

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const { user, isAuthenticated, isLoading } = useAuth();

  useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      router.push('/login');
    }
    if (!isLoading && isAuthenticated && user?.role === 'user') {
      router.push('/dashboard');
    }
  }, [isAuthenticated, isLoading, user, router]);

  if (isLoading) {
    return (
      <div className="flex h-screen items-center justify-center">
        <div className="h-16 w-16 animate-spin rounded-full border-b-2 border-primary" />
      </div>
    );
  }

  if (!isAuthenticated || user?.role === 'user') {
    return null;
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Admin Header */}
      <header className="border-b bg-white">
        <div className="mx-auto flex h-14 max-w-7xl items-center justify-between px-4">
          <div className="flex items-center gap-4">
            <Link href="/dashboard" className="text-sm text-muted-foreground hover:text-foreground flex items-center gap-1">
              <ArrowRight className="h-4 w-4" />
              Back to App
            </Link>
            <span className="text-sm font-semibold text-primary">Admin Panel</span>
          </div>
          <span className="text-sm text-muted-foreground">{user?.email}</span>
        </div>
      </header>

      <div className="mx-auto flex max-w-7xl gap-6 px-4 py-6">
        {/* Admin Sidebar */}
        <nav className="hidden w-48 shrink-0 md:block">
          <ul className="space-y-1">
            {adminNav.map((item) => (
              <li key={item.href}>
                <Link
                  href={item.href}
                  className="flex items-center gap-2 rounded-lg px-3 py-2 text-sm hover:bg-muted transition-colors"
                >
                  <item.icon className="h-4 w-4" />
                  {item.label}
                </Link>
              </li>
            ))}
          </ul>
        </nav>

        {/* Content */}
        <main className="flex-1 min-w-0">{children}</main>
      </div>
    </div>
  );
}
