import Link from 'next/link';
import { ArrowRight, FileX } from 'lucide-react';
import { Button } from '@/components/ui/button';

/**
 * 404 page for when a report is not found.
 */
export default function ReportNotFound() {
  return (
    <div className="py-16 text-center" dir="rtl">
      <div className="max-w-md mx-auto">
        <FileX className="h-16 w-16 mx-auto text-muted-foreground mb-6" />
        <h1 className="text-2xl font-bold mb-3 font-vazir">گزارش یافت نشد</h1>
        <p className="text-muted-foreground mb-6">
          گزارش مورد نظر شما وجود ندارد یا حذف شده است.
        </p>
        <Button asChild>
          <Link href="/dashboard/reports" className="gap-2">
            <ArrowRight className="h-4 w-4" />
            بازگشت به لیست گزارش‌ها
          </Link>
        </Button>
      </div>
    </div>
  );
}
