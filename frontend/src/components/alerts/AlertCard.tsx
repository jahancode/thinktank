'use client';

import { Bell, BellOff, Trash2, Edit2, Mail, MessageCircle } from 'lucide-react';
import { Card, CardContent, CardHeader } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Switch } from '@/components/ui/switch';
import { Skeleton } from '@/components/ui/skeleton';
import type { AlertResponse } from '@/types/api';
import { formatDistanceToNow } from 'date-fns';
import { faIR } from 'date-fns/locale';

interface AlertCardProps {
  alert: AlertResponse;
  onToggle: (alertId: string, isActive: boolean) => void;
  onEdit: (alert: AlertResponse) => void;
  onDelete: (alertId: string) => void;
  isToggling?: boolean;
  isDeleting?: boolean;
}

// Channel icons and labels
const CHANNEL_INFO: Record<string, { icon: React.ReactNode; label: string }> = {
  email: { icon: <Mail className="w-3 h-3" />, label: 'ایمیل' },
  telegram: { icon: <MessageCircle className="w-3 h-3" />, label: 'تلگرام' },
  push: { icon: <Bell className="w-3 h-3" />, label: 'اعلان' },
  in_app: { icon: <Bell className="w-3 h-3" />, label: 'اپلیکیشن' },
};

/**
 * Card component for displaying an alert.
 */
export function AlertCard({
  alert,
  onToggle,
  onEdit,
  onDelete,
  isToggling,
  isDeleting,
}: AlertCardProps) {
  const lastTriggered = alert.last_triggered_at
    ? formatDistanceToNow(new Date(alert.last_triggered_at), {
        addSuffix: true,
        locale: faIR,
      })
    : null;

  return (
    <Card className={!alert.is_active ? 'opacity-60' : ''}>
      <CardHeader className="pb-2">
        <div className="flex items-start justify-between gap-4">
          {/* Keyword */}
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 mb-1">
              {alert.is_active ? (
                <Bell className="w-4 h-4 text-primary flex-shrink-0" />
              ) : (
                <BellOff className="w-4 h-4 text-muted-foreground flex-shrink-0" />
              )}
              <h3 className="font-semibold text-lg truncate">{alert.keyword}</h3>
            </div>
            {alert.keyword_fa && (
              <p className="text-sm text-muted-foreground font-vazir">
                {alert.keyword_fa}
              </p>
            )}
          </div>

          {/* Toggle Switch */}
          <Switch
            checked={alert.is_active}
            onCheckedChange={(checked) => onToggle(alert.id, checked)}
            disabled={isToggling}
          />
        </div>
      </CardHeader>

      <CardContent>
        {/* Notification Channels */}
        <div className="flex flex-wrap gap-1 mb-3">
          {alert.notification_channels.map((channel) => {
            const info = CHANNEL_INFO[channel];
            if (!info) return null;
            return (
              <Badge key={channel} variant="secondary" className="gap-1">
                {info.icon}
                {info.label}
              </Badge>
            );
          })}
        </div>

        {/* Stats */}
        <div className="flex items-center justify-between text-xs text-muted-foreground mb-3">
          <span>تعداد فعال‌سازی: {alert.trigger_count}</span>
          {lastTriggered && <span>آخرین فعال‌سازی: {lastTriggered}</span>}
        </div>

        {/* Actions */}
        <div className="flex items-center gap-2">
          <Button
            variant="outline"
            size="sm"
            className="gap-1"
            onClick={() => onEdit(alert)}
          >
            <Edit2 className="w-3 h-3" />
            ویرایش
          </Button>
          <Button
            variant="outline"
            size="sm"
            className="gap-1 text-destructive hover:text-destructive"
            onClick={() => onDelete(alert.id)}
            disabled={isDeleting}
          >
            <Trash2 className="w-3 h-3" />
            حذف
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}

/**
 * Skeleton loader for AlertCard.
 */
export function AlertCardSkeleton() {
  return (
    <Card>
      <CardHeader className="pb-2">
        <div className="flex items-start justify-between gap-4">
          <div className="flex-1">
            <Skeleton className="h-6 w-3/4 mb-2" />
            <Skeleton className="h-4 w-1/2" />
          </div>
          <Skeleton className="h-6 w-10 rounded-full" />
        </div>
      </CardHeader>
      <CardContent>
        <div className="flex gap-1 mb-3">
          <Skeleton className="h-5 w-16" />
          <Skeleton className="h-5 w-16" />
        </div>
        <Skeleton className="h-4 w-full mb-3" />
        <div className="flex gap-2">
          <Skeleton className="h-8 w-20" />
          <Skeleton className="h-8 w-16" />
        </div>
      </CardContent>
    </Card>
  );
}
