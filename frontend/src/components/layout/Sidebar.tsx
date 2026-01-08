'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import {
  Home,
  FileText,
  Search,
  BookmarkIcon,
  Bell,
  Globe,
  Settings,
  TrendingUp,
} from 'lucide-react';
import { cn } from '@/lib/utils/cn';
import { Separator } from '@/components/ui/separator';
import { Badge } from '@/components/ui/badge';

const navigation = [
  { name: 'داشبورد', href: '/dashboard', icon: Home },
  { name: 'گزارش‌ها', href: '/reports', icon: FileText },
  { name: 'جستجو', href: '/search', icon: Search },
  { name: 'ذخیره‌شده‌ها', href: '/saved', icon: BookmarkIcon },
  { name: 'هشدارها', href: '/alerts', icon: Bell, badge: 2 },
];

const categories = [
  { name: 'منابع', href: '/sources', icon: Globe },
  { name: 'پرطرفدارها', href: '/trending', icon: TrendingUp },
];

const bottom = [{ name: 'تنظیمات', href: '/settings', icon: Settings }];

interface SidebarProps {
  className?: string;
}

export function Sidebar({ className }: SidebarProps) {
  const pathname = usePathname();

  return (
    <div className={cn('flex h-full flex-col bg-white', className)}>
      {/* Main Navigation */}
      <nav className="flex-1 space-y-1 px-3 py-4">
        <div className="space-y-1">
          {navigation.map((item) => {
            const isActive = pathname === item.href || pathname?.startsWith(item.href + '/');
            return (
              <Link
                key={item.name}
                href={item.href}
                className={cn(
                  'group flex items-center justify-between rounded-md px-3 py-2 text-sm font-medium transition-colors',
                  isActive
                    ? 'bg-primary/10 text-primary'
                    : 'text-gray-700 hover:bg-gray-100 hover:text-gray-900'
                )}
              >
                <div className="flex items-center gap-3">
                  <item.icon className={cn('h-5 w-5', isActive ? 'text-primary' : 'text-gray-500')} />
                  <span>{item.name}</span>
                </div>
                {item.badge && (
                  <Badge variant="secondary" className="h-5 min-w-[20px] px-1">
                    {item.badge}
                  </Badge>
                )}
              </Link>
            );
          })}
        </div>

        <Separator className="my-4" />

        {/* Categories */}
        <div className="space-y-1">
          <h3 className="px-3 text-xs font-semibold uppercase tracking-wider text-gray-500">
            دسته‌بندی‌ها
          </h3>
          {categories.map((item) => {
            const isActive = pathname === item.href;
            return (
              <Link
                key={item.name}
                href={item.href}
                className={cn(
                  'group flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors',
                  isActive
                    ? 'bg-primary/10 text-primary'
                    : 'text-gray-700 hover:bg-gray-100 hover:text-gray-900'
                )}
              >
                <item.icon className={cn('h-5 w-5', isActive ? 'text-primary' : 'text-gray-500')} />
                <span>{item.name}</span>
              </Link>
            );
          })}
        </div>
      </nav>

      {/* Bottom Navigation */}
      <div className="border-t px-3 py-4">
        {bottom.map((item) => {
          const isActive = pathname === item.href || pathname?.startsWith(item.href + '/');
          return (
            <Link
              key={item.name}
              href={item.href}
              className={cn(
                'group flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors',
                isActive
                  ? 'bg-primary/10 text-primary'
                  : 'text-gray-700 hover:bg-gray-100 hover:text-gray-900'
              )}
            >
              <item.icon className={cn('h-5 w-5', isActive ? 'text-primary' : 'text-gray-500')} />
              <span>{item.name}</span>
            </Link>
          );
        })}
      </div>
    </div>
  );
}
