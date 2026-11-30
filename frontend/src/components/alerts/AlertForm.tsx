'use client';

import { useState, useEffect } from 'react';
import { X } from 'lucide-react';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Checkbox } from '@/components/ui/checkbox';
import type { AlertResponse } from '@/types/api';

interface AlertFormProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onSubmit: (data: AlertFormData) => void;
  alert?: AlertResponse | null;
  isLoading?: boolean;
}

export interface AlertFormData {
  keyword: string;
  keyword_fa?: string;
  notification_channels: ('email' | 'telegram' | 'push' | 'in_app')[];
}

const CHANNELS = [
  { id: 'email' as const, label: 'ایمیل', description: 'دریافت هشدار از طریق ایمیل' },
  { id: 'telegram' as const, label: 'تلگرام', description: 'دریافت هشدار در تلگرام' },
  { id: 'in_app' as const, label: 'اپلیکیشن', description: 'دریافت اعلان در داخل سایت' },
];

/**
 * Form dialog for creating/editing alerts.
 */
export function AlertForm({
  open,
  onOpenChange,
  onSubmit,
  alert,
  isLoading,
}: AlertFormProps) {
  const [keyword, setKeyword] = useState('');
  const [keywordFa, setKeywordFa] = useState('');
  const [channels, setChannels] = useState<Set<string>>(new Set(['in_app']));

  const isEditing = !!alert;

  // Reset form when dialog opens/closes or alert changes
  useEffect(() => {
    if (open && alert) {
      setKeyword(alert.keyword);
      setKeywordFa(alert.keyword_fa || '');
      setChannels(new Set(alert.notification_channels));
    } else if (open) {
      setKeyword('');
      setKeywordFa('');
      setChannels(new Set(['in_app']));
    }
  }, [open, alert]);

  const handleChannelToggle = (channelId: string) => {
    const newChannels = new Set(channels);
    if (newChannels.has(channelId)) {
      newChannels.delete(channelId);
    } else {
      newChannels.add(channelId);
    }
    setChannels(newChannels);
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();

    if (!keyword.trim()) return;
    if (channels.size === 0) return;

    onSubmit({
      keyword: keyword.trim(),
      keyword_fa: keywordFa.trim() || undefined,
      notification_channels: Array.from(channels) as AlertFormData['notification_channels'],
    });
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md" dir="rtl">
        <DialogHeader>
          <DialogTitle className="font-vazir">
            {isEditing ? 'ویرایش هشدار' : 'ایجاد هشدار جدید'}
          </DialogTitle>
        </DialogHeader>

        <form onSubmit={handleSubmit} className="space-y-4">
          {/* Keyword (English) */}
          <div className="space-y-2">
            <Label htmlFor="keyword">کلمه کلیدی (انگلیسی)</Label>
            <Input
              id="keyword"
              value={keyword}
              onChange={(e) => setKeyword(e.target.value)}
              placeholder="مثال: Iran nuclear"
              dir="ltr"
              className="text-left"
              required
              minLength={2}
              maxLength={255}
            />
            <p className="text-xs text-muted-foreground">
              کلمه یا عبارتی که می‌خواهید در گزارش‌های جدید جستجو شود
            </p>
          </div>

          {/* Keyword (Persian) - Optional */}
          <div className="space-y-2">
            <Label htmlFor="keyword_fa">کلمه کلیدی (فارسی - اختیاری)</Label>
            <Input
              id="keyword_fa"
              value={keywordFa}
              onChange={(e) => setKeywordFa(e.target.value)}
              placeholder="مثال: هسته‌ای ایران"
              className="font-vazir"
            />
            <p className="text-xs text-muted-foreground">
              ترجمه فارسی برای جستجو در متن ترجمه شده
            </p>
          </div>

          {/* Notification Channels */}
          <div className="space-y-2">
            <Label>کانال‌های اطلاع‌رسانی</Label>
            <div className="space-y-2">
              {CHANNELS.filter(channel => ['email', 'in_app'].includes(channel.id)).map((channel) => (
                <div
                  key={channel.id}
                  className="flex items-start gap-3 p-3 border rounded-lg"
                >
                  <Checkbox
                    id={channel.id}
                    checked={channels.has(channel.id)}
                    onCheckedChange={() => handleChannelToggle(channel.id)}
                  />
                  <div>
                    <Label
                      htmlFor={channel.id}
                      className="font-medium cursor-pointer"
                    >
                      {channel.label}
                    </Label>
                    <p className="text-xs text-muted-foreground">
                      {channel.description}
                    </p>
                  </div>
                </div>
              ))}
            </div>
            {channels.size === 0 && (
              <p className="text-xs text-destructive">
                حداقل یک کانال اطلاع‌رسانی انتخاب کنید
              </p>
            )}
          </div>

          <DialogFooter className="gap-2 sm:gap-0">
            <Button
              type="button"
              variant="outline"
              onClick={() => onOpenChange(false)}
            >
              انصراف
            </Button>
            <Button
              type="submit"
              disabled={!keyword.trim() || channels.size === 0 || isLoading}
            >
              {isLoading ? 'در حال ذخیره...' : isEditing ? 'ذخیره تغییرات' : 'ایجاد هشدار'}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
