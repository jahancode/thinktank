'use client';

import { useState } from 'react';
import { Building2, RefreshCw } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { SourceCard, SourceCardSkeleton } from '@/components/sources/SourceCard';
import { useSourcesByCategory, CATEGORY_LABELS } from '@/lib/hooks/useSources';
import { cn } from '@/lib/utils/cn';

// Category order for display
const CATEGORY_ORDER = [
  'us_foreign_policy',
  'us_domestic',
  'european',
  'israeli',
  'other',
];

/**
 * Sources listing page - browse think tanks by category.
 */
export default function SourcesPage() {
  const [activeCategory, setActiveCategory] = useState<string>('all');
  const { data: sources, groupedSources, isLoading, isError, refetch, isRefetching } =
    useSourcesByCategory();

  // Get categories that have sources
  const availableCategories = CATEGORY_ORDER.filter(
    (cat) => groupedSources?.[cat]?.length
  );

  // Filter sources by category
  const filteredSources =
    activeCategory === 'all'
      ? sources
      : groupedSources?.[activeCategory] || [];

  return (
    <div className="space-y-6" dir="rtl">
      {/* Page Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold font-vazir flex items-center gap-2">
            <Building2 className="w-6 h-6" />
            اندیشکده‌ها
          </h1>
          <p className="text-sm text-muted-foreground mt-1">
            مرور و دنبال کردن اندیشکده‌های بین‌المللی
          </p>
        </div>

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
      </div>

      {/* Category Tabs */}
      <Tabs value={activeCategory} onValueChange={setActiveCategory}>
        <TabsList className="flex-wrap h-auto gap-1">
          <TabsTrigger value="all" className="font-vazir">
            همه
          </TabsTrigger>
          {availableCategories.map((category) => (
            <TabsTrigger key={category} value={category} className="font-vazir">
              {CATEGORY_LABELS[category] || category}
            </TabsTrigger>
          ))}
        </TabsList>

        <TabsContent value={activeCategory} className="mt-6">
          {/* Sources Count */}
          {!isLoading && filteredSources && (
            <p className="text-sm text-muted-foreground mb-4">
              {filteredSources.length} اندیشکده
            </p>
          )}

          {/* Sources Grid */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {/* Loading State */}
            {isLoading && (
              <>
                {[...Array(6)].map((_, i) => (
                  <SourceCardSkeleton key={i} />
                ))}
              </>
            )}

            {/* Sources */}
            {!isLoading &&
              filteredSources?.map((source) => (
                <SourceCard key={source.id} source={source} />
              ))}
          </div>

          {/* Empty State */}
          {!isLoading && (!filteredSources || filteredSources.length === 0) && (
            <div className="text-center py-12">
              <div className="text-4xl mb-4">🏛️</div>
              <h3 className="text-lg font-semibold mb-2 font-vazir">
                اندیشکده‌ای یافت نشد
              </h3>
              <p className="text-muted-foreground">
                در این دسته‌بندی اندیشکده‌ای وجود ندارد.
              </p>
            </div>
          )}
        </TabsContent>
      </Tabs>

      {/* Error State */}
      {isError && (
        <div className="text-center py-8 text-destructive">
          <p className="mb-4">خطا در دریافت اندیشکده‌ها</p>
          <Button variant="outline" onClick={() => refetch()}>
            تلاش مجدد
          </Button>
        </div>
      )}
    </div>
  );
}
