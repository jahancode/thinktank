'use client';

import { useState } from 'react';
import { Filter, X, ChevronDown, SortAsc, SortDesc } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
  DropdownMenuSeparator,
  DropdownMenuLabel,
} from '@/components/ui/dropdown-menu';
import { cn } from '@/lib/utils/cn';
import type { ReportFilters as ReportFiltersType, SourceBrief, TagBrief } from '@/types/api';

interface ReportFiltersProps {
  filters: ReportFiltersType;
  onFiltersChange: (filters: ReportFiltersType) => void;
  sources?: SourceBrief[];
  tags?: TagBrief[];
  className?: string;
}

const SORT_OPTIONS = [
  { value: '-published_at', label: 'جدیدترین', icon: SortDesc },
  { value: 'published_at', label: 'قدیمی\u200Cترین', icon: SortAsc },
  { value: '-view_count', label: 'پربازدیدترین', icon: SortDesc },
  { value: '-save_count', label: 'محبوب\u200Cترین', icon: SortDesc },
];

/**
 * ReportFilters component for filtering and sorting reports.
 */
export function ReportFilters({
  filters,
  onFiltersChange,
  sources = [],
  tags = [],
  className,
}: ReportFiltersProps) {
  const [showMobileFilters, setShowMobileFilters] = useState(false);

  const updateFilter = (key: keyof ReportFiltersType, value: string | undefined) => {
    onFiltersChange({
      ...filters,
      [key]: value,
      page: 1, // Reset to first page when filter changes
    });
  };

  const clearFilters = () => {
    onFiltersChange({
      sort: '-published_at',
    });
  };

  const activeFiltersCount = [
    filters.source_id,
    filters.tag_slug,
    filters.date_from,
    filters.date_to,
  ].filter(Boolean).length;

  const selectedSource = sources.find((s) => s.id === filters.source_id);
  const selectedTag = tags.find((t) => t.slug === filters.tag_slug);
  const selectedSort = SORT_OPTIONS.find((s) => s.value === filters.sort) || SORT_OPTIONS[0];

  return (
    <div className={cn('space-y-4', className)} dir="rtl">
      {/* Desktop Filters */}
      <div className="hidden md:flex items-center gap-3 flex-wrap">
        {/* Source Filter */}
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="outline" className="gap-2">
              {selectedSource ? selectedSource.name : 'منبع'}
              <ChevronDown className="h-4 w-4" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="w-56">
            <DropdownMenuLabel>انتخاب منبع</DropdownMenuLabel>
            <DropdownMenuSeparator />
            <DropdownMenuItem onClick={() => updateFilter('source_id', undefined)}>
              همه منابع
            </DropdownMenuItem>
            <DropdownMenuSeparator />
            {sources.map((source) => (
              <DropdownMenuItem
                key={source.id}
                onClick={() => updateFilter('source_id', source.id)}
                className={cn(
                  source.id === filters.source_id && 'bg-primary/10'
                )}
              >
                {source.name}
              </DropdownMenuItem>
            ))}
          </DropdownMenuContent>
        </DropdownMenu>

        {/* Tag Filter */}
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="outline" className="gap-2">
              {selectedTag ? (selectedTag.name_fa || selectedTag.name_en) : 'موضوع'}
              <ChevronDown className="h-4 w-4" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="w-56 max-h-64 overflow-y-auto">
            <DropdownMenuLabel>انتخاب موضوع</DropdownMenuLabel>
            <DropdownMenuSeparator />
            <DropdownMenuItem onClick={() => updateFilter('tag_slug', undefined)}>
              همه موضوعات
            </DropdownMenuItem>
            <DropdownMenuSeparator />
            {tags.map((tag) => (
              <DropdownMenuItem
                key={tag.id}
                onClick={() => updateFilter('tag_slug', tag.slug)}
                className={cn(
                  tag.slug === filters.tag_slug && 'bg-primary/10'
                )}
              >
                {tag.name_fa || tag.name_en}
              </DropdownMenuItem>
            ))}
          </DropdownMenuContent>
        </DropdownMenu>

        {/* Date Range */}
        <div className="flex items-center gap-2">
          <Label className="text-sm text-muted-foreground">از:</Label>
          <Input
            type="date"
            value={filters.date_from || ''}
            onChange={(e) => updateFilter('date_from', e.target.value || undefined)}
            className="w-36"
          />
          <Label className="text-sm text-muted-foreground">تا:</Label>
          <Input
            type="date"
            value={filters.date_to || ''}
            onChange={(e) => updateFilter('date_to', e.target.value || undefined)}
            className="w-36"
          />
        </div>

        {/* Sort */}
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="outline" className="gap-2">
              <selectedSort.icon className="h-4 w-4" />
              {selectedSort.label}
              <ChevronDown className="h-4 w-4" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end">
            <DropdownMenuLabel>ترتیب نمایش</DropdownMenuLabel>
            <DropdownMenuSeparator />
            {SORT_OPTIONS.map((option) => (
              <DropdownMenuItem
                key={option.value}
                onClick={() => updateFilter('sort', option.value)}
                className={cn(
                  option.value === filters.sort && 'bg-primary/10'
                )}
              >
                <option.icon className="h-4 w-4 ml-2" />
                {option.label}
              </DropdownMenuItem>
            ))}
          </DropdownMenuContent>
        </DropdownMenu>

        {/* Clear Filters */}
        {activeFiltersCount > 0 && (
          <Button variant="ghost" size="sm" onClick={clearFilters} className="text-destructive">
            <X className="h-4 w-4 ml-1" />
            پاک کردن فیلترها
          </Button>
        )}
      </div>

      {/* Mobile Filter Button */}
      <div className="md:hidden flex items-center justify-between">
        <Button
          variant="outline"
          onClick={() => setShowMobileFilters(!showMobileFilters)}
          className="gap-2"
        >
          <Filter className="h-4 w-4" />
          فیلترها
          {activeFiltersCount > 0 && (
            <Badge variant="secondary" className="mr-1">
              {activeFiltersCount}
            </Badge>
          )}
        </Button>

        {/* Mobile Sort */}
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="outline" size="sm" className="gap-2">
              <selectedSort.icon className="h-4 w-4" />
              {selectedSort.label}
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="start">
            {SORT_OPTIONS.map((option) => (
              <DropdownMenuItem
                key={option.value}
                onClick={() => updateFilter('sort', option.value)}
              >
                <option.icon className="h-4 w-4 ml-2" />
                {option.label}
              </DropdownMenuItem>
            ))}
          </DropdownMenuContent>
        </DropdownMenu>
      </div>

      {/* Mobile Filter Panel */}
      {showMobileFilters && (
        <div className="md:hidden p-4 border rounded-lg bg-card space-y-4">
          {/* Source */}
          <div>
            <Label className="text-sm font-medium">منبع</Label>
            <select
              value={filters.source_id || ''}
              onChange={(e) => updateFilter('source_id', e.target.value || undefined)}
              className="w-full mt-1 p-2 border rounded-md bg-background"
            >
              <option value="">همه منابع</option>
              {sources.map((source) => (
                <option key={source.id} value={source.id}>
                  {source.name}
                </option>
              ))}
            </select>
          </div>

          {/* Tag */}
          <div>
            <Label className="text-sm font-medium">موضوع</Label>
            <select
              value={filters.tag_slug || ''}
              onChange={(e) => updateFilter('tag_slug', e.target.value || undefined)}
              className="w-full mt-1 p-2 border rounded-md bg-background"
            >
              <option value="">همه موضوعات</option>
              {tags.map((tag) => (
                <option key={tag.id} value={tag.slug}>
                  {tag.name_fa || tag.name_en}
                </option>
              ))}
            </select>
          </div>

          {/* Date Range */}
          <div className="grid grid-cols-2 gap-3">
            <div>
              <Label className="text-sm font-medium">از تاریخ</Label>
              <Input
                type="date"
                value={filters.date_from || ''}
                onChange={(e) => updateFilter('date_from', e.target.value || undefined)}
                className="mt-1"
              />
            </div>
            <div>
              <Label className="text-sm font-medium">تا تاریخ</Label>
              <Input
                type="date"
                value={filters.date_to || ''}
                onChange={(e) => updateFilter('date_to', e.target.value || undefined)}
                className="mt-1"
              />
            </div>
          </div>

          {/* Actions */}
          <div className="flex items-center gap-2 pt-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => setShowMobileFilters(false)}
              className="flex-1"
            >
              بستن
            </Button>
            {activeFiltersCount > 0 && (
              <Button
                variant="ghost"
                size="sm"
                onClick={clearFilters}
                className="text-destructive"
              >
                پاک کردن
              </Button>
            )}
          </div>
        </div>
      )}

      {/* Active Filters Display */}
      {activeFiltersCount > 0 && (
        <div className="flex flex-wrap gap-2">
          {selectedSource && (
            <Badge variant="secondary" className="gap-1">
              {selectedSource.name}
              <button
                onClick={() => updateFilter('source_id', undefined)}
                className="mr-1 hover:text-destructive"
              >
                <X className="h-3 w-3" />
              </button>
            </Badge>
          )}
          {selectedTag && (
            <Badge variant="secondary" className="gap-1">
              {selectedTag.name_fa || selectedTag.name_en}
              <button
                onClick={() => updateFilter('tag_slug', undefined)}
                className="mr-1 hover:text-destructive"
              >
                <X className="h-3 w-3" />
              </button>
            </Badge>
          )}
          {filters.date_from && (
            <Badge variant="secondary" className="gap-1">
              از: {filters.date_from}
              <button
                onClick={() => updateFilter('date_from', undefined)}
                className="mr-1 hover:text-destructive"
              >
                <X className="h-3 w-3" />
              </button>
            </Badge>
          )}
          {filters.date_to && (
            <Badge variant="secondary" className="gap-1">
              تا: {filters.date_to}
              <button
                onClick={() => updateFilter('date_to', undefined)}
                className="mr-1 hover:text-destructive"
              >
                <X className="h-3 w-3" />
              </button>
            </Badge>
          )}
        </div>
      )}
    </div>
  );
}

export default ReportFilters;
