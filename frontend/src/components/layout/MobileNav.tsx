'use client';

import { useState, useEffect } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { Home, FileText, Search, BookmarkIcon, Menu, X } from 'lucide-react';
import { cn } from '@/lib/utils/cn';
import { Button } from '@/components/ui/button';
import { Sidebar } from './Sidebar';

const mobileNav = [
  { name: 'خانه', href: '/dashboard', icon: Home },
  { name: 'گزارش‌ها', href: '/dashboard/reports', icon: FileText },
  { name: 'جستجو', href: '/dashboard/reports?search=true', icon: Search },
  { name: 'ذخیره', href: '/dashboard/saved', icon: BookmarkIcon },
];

interface MobileNavProps {
  isOpen: boolean;
  onClose: () => void;
}

export function MobileNavDrawer({ isOpen, onClose }: MobileNavProps) {
  useEffect(() => {
    if (isOpen) {
      document.body.style.overflow = 'hidden';
    } else {
      document.body.style.overflow = 'unset';
    }
    return () => {
      document.body.style.overflow = 'unset';
    };
  }, [isOpen]);

  if (!isOpen) return null;

  return (
    <>
      {/* Backdrop */}
      <div
        className="fixed inset-0 z-40 bg-black/50 lg:hidden"
        onClick={onClose}
      />

      {/* Drawer */}
      <div className="fixed inset-y-0 right-0 z-50 w-64 bg-white shadow-xl lg:hidden">
        <div className="flex h-16 items-center justify-between border-b px-4">
          <span className="text-lg font-bold">منو</span>
          <Button variant="ghost" size="icon" onClick={onClose}>
            <X className="h-6 w-6" />
          </Button>
        </div>
        <Sidebar />
      </div>
    </>
  );
}

export function MobileNav() {
  const pathname = usePathname();

  return (
    <div className="fixed bottom-0 left-0 right-0 z-40 border-t bg-white lg:hidden">
      <nav className="flex items-center justify-around px-2 py-2">
        {mobileNav.map((item) => {
          const isActive = pathname === item.href || pathname?.startsWith(item.href + '/');
          return (
            <Link
              key={item.name}
              href={item.href}
              className={cn(
                'flex flex-col items-center gap-1 rounded-md px-3 py-2 text-xs font-medium transition-colors',
                isActive ? 'text-primary' : 'text-gray-600'
              )}
            >
              <item.icon className={cn('h-6 w-6', isActive && 'fill-primary/20')} />
              <span>{item.name}</span>
            </Link>
          );
        })}
      </nav>
    </div>
  );
}
