'use client';

import { useState } from 'react';
import { Bell, Plus, RefreshCw } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { AlertCard, AlertCardSkeleton } from '@/components/alerts/AlertCard';
import { AlertForm, type AlertFormData } from '@/components/alerts/AlertForm';
import {
  useAlerts,
  useCreateAlert,
  useUpdateAlert,
  useDeleteAlert,
  useToggleAlert,
} from '@/lib/hooks/useAlerts';
import type { AlertResponse } from '@/types/api';
import { cn } from '@/lib/utils/cn';

/**
 * Alerts management page - create and manage keyword alerts.
 */
export default function AlertsPage() {
  const [formOpen, setFormOpen] = useState(false);
  const [editingAlert, setEditingAlert] = useState<AlertResponse | null>(null);

  // Fetch alerts
  const { data, isLoading, isError, refetch, isRefetching } = useAlerts();
  const alerts = data?.data || [];

  // Mutations
  const createAlertMutation = useCreateAlert();
  const updateAlertMutation = useUpdateAlert();
  const deleteAlertMutation = useDeleteAlert();
  const toggleAlertMutation = useToggleAlert();

  // Handle form submit
  const handleSubmit = (formData: AlertFormData) => {
    if (editingAlert) {
      updateAlertMutation.mutate(
        { alertId: editingAlert.id, data: formData },
        {
          onSuccess: () => {
            setFormOpen(false);
            setEditingAlert(null);
          },
        }
      );
    } else {
      createAlertMutation.mutate(formData, {
        onSuccess: () => {
          setFormOpen(false);
        },
      });
    }
  };

  // Handle edit
  const handleEdit = (alert: AlertResponse) => {
    setEditingAlert(alert);
    setFormOpen(true);
  };

  // Handle delete
  const handleDelete = (alertId: string) => {
    if (window.confirm('آیا از حذف این هشدار مطمئن هستید؟')) {
      deleteAlertMutation.mutate(alertId);
    }
  };

  // Handle toggle
  const handleToggle = (alertId: string, isActive: boolean) => {
    toggleAlertMutation.mutate({ alertId, isActive });
  };

  // Close form
  const handleCloseForm = () => {
    setFormOpen(false);
    setEditingAlert(null);
  };

  return (
    <div className="space-y-6" dir="rtl">
      {/* Page Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold font-vazir flex items-center gap-2">
            <Bell className="w-6 h-6" />
            هشدارها
          </h1>
          <p className="text-sm text-muted-foreground mt-1">
            با ایجاد هشدار، از انتشار گزارش‌های جدید با کلمات کلیدی مورد نظرتان مطلع شوید
          </p>
        </div>

        <div className="flex gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={() => refetch()}
            disabled={isRefetching}
            className="gap-2"
          >
            <RefreshCw className={cn('h-4 w-4', isRefetching && 'animate-spin')} />
            بروزرسانی
          </Button>
          <Button size="sm" className="gap-2" onClick={() => setFormOpen(true)}>
            <Plus className="h-4 w-4" />
            هشدار جدید
          </Button>
        </div>
      </div>

      {/* Alerts Count */}
      {!isLoading && alerts.length > 0 && (
        <p className="text-sm text-muted-foreground">
          {alerts.length} هشدار ({alerts.filter((a) => a.is_active).length} فعال)
        </p>
      )}

      {/* Alerts Grid */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {/* Loading State */}
        {isLoading && (
          <>
            {[...Array(3)].map((_, i) => (
              <AlertCardSkeleton key={i} />
            ))}
          </>
        )}

        {/* Alerts */}
        {!isLoading &&
          alerts.map((alert) => (
            <AlertCard
              key={alert.id}
              alert={alert}
              onToggle={handleToggle}
              onEdit={handleEdit}
              onDelete={handleDelete}
              isToggling={
                toggleAlertMutation.isPending &&
                toggleAlertMutation.variables?.alertId === alert.id
              }
              isDeleting={
                deleteAlertMutation.isPending &&
                deleteAlertMutation.variables === alert.id
              }
            />
          ))}
      </div>

      {/* Empty State */}
      {!isLoading && alerts.length === 0 && (
        <div className="text-center py-12">
          <div className="text-4xl mb-4">🔔</div>
          <h3 className="text-lg font-semibold mb-2 font-vazir">
            هشداری ایجاد نشده
          </h3>
          <p className="text-muted-foreground mb-4">
            با ایجاد هشدار، هر زمان گزارش جدیدی با کلمه کلیدی مورد نظرتان منتشر شد،
            به شما اطلاع داده می‌شود.
          </p>
          <Button onClick={() => setFormOpen(true)}>
            <Plus className="h-4 w-4 ml-2" />
            ایجاد اولین هشدار
          </Button>
        </div>
      )}

      {/* Error State */}
      {isError && (
        <div className="text-center py-8 text-destructive">
          <p className="mb-4">خطا در دریافت هشدارها</p>
          <Button variant="outline" onClick={() => refetch()}>
            تلاش مجدد
          </Button>
        </div>
      )}

      {/* Alert Form Dialog */}
      <AlertForm
        open={formOpen}
        onOpenChange={handleCloseForm}
        onSubmit={handleSubmit}
        alert={editingAlert}
        isLoading={createAlertMutation.isPending || updateAlertMutation.isPending}
      />
    </div>
  );
}
