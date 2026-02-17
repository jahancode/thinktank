'use client';

import Link from 'next/link';
import Image from 'next/image';
import { Bookmark, BookmarkCheck, Clock, Eye, Calendar, User } from 'lucide-react';
import { Card, CardContent, CardFooter } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils/cn';
import { formatDate, formatRelative, convertToPersianNumbers } from '@/lib/utils/date';
import type { ReportListItem } from '@/types/api';

interface ReportCardProps {
  report: ReportListItem;
  onSave?: (reportId: string) => void;
  onUnsave?: (reportId: string) => void;
  isSaved?: boolean;
  isSaving?: boolean;
  className?: string;
}

/**
 * ReportCard component for displaying report previews in a list/grid.
 * Shows title (Persian primary), source, date, summary, and metadata.
 */
export function ReportCard({
  report,
  onSave,
  onUnsave,
  isSaved = false,
  isSaving = false,
  className,
}: ReportCardProps) {
  const {
    id,
    title_fa,
    title_en,
    summary_fa,
    summary_en,
    source,
    authors,
    published_at,
    read_time_minutes,
    view_count,
    save_count,
    content_type,
    article_type,
    is_paid,
    tags,
  } = report;

  // Use Persian title if available, otherwise English
  const displayTitle = title_fa || title_en;
  const displaySummary = summary_fa || summary_en;
  const isRtl = !!title_fa;

  const handleSaveClick = (e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (isSaved && onUnsave) {
      onUnsave(id);
    } else if (onSave) {
      onSave(id);
    }
  };

  return (
    <Card className={cn('group hover:shadow-md transition-shadow', className)}>
      <Link href={`/dashboard/reports/${id}`}>
        <CardContent className="p-4">
          {/* Source and Date Header */}
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              {source?.logo_url ? (
                <Image
                  src={source.logo_url}
                  alt={source.name}
                  width={24}
                  height={24}
                  className="rounded"
                />
              ) : (
                <div className="w-6 h-6 bg-muted rounded flex items-center justify-center text-xs font-bold">
                  {source?.name?.charAt(0) || '?'}
                </div>
              )}
              <span className="text-sm text-muted-foreground">
                {source?.name || 'Unknown Source'}
              </span>
            </div>

            {published_at && (
              <span className="text-xs text-muted-foreground flex items-center gap-1">
                <Calendar className="h-3 w-3" />
                {formatRelative(published_at)}
              </span>
            )}
          </div>

          {/* Article Type Badge */}
          {article_type && article_type !== 'article' && (
            <Badge className="mb-2 bg-blue-100 text-blue-800 hover:bg-blue-100 border-blue-200 text-xs">
              {{ event: 'رویداد', podcast: 'پادکست', video: 'ویدیو', commentary: 'دیدگاه' }[article_type] || article_type}
            </Badge>
          )}

          {/* Title */}
          <h3
            dir={isRtl ? 'rtl' : 'ltr'}
            className={cn(
              'font-semibold text-lg mb-2 line-clamp-2 group-hover:text-primary transition-colors',
              isRtl && 'font-vazir text-right'
            )}
          >
            {displayTitle}
          </h3>

          {/* Summary */}
          {displaySummary && (
            <p
              dir={isRtl ? 'rtl' : 'ltr'}
              className={cn(
                'text-sm text-muted-foreground line-clamp-3 mb-3',
                isRtl && 'font-vazir text-right'
              )}
            >
              {displaySummary}
            </p>
          )}

          {/* Tags */}
          {tags && tags.length > 0 && (
            <div className="flex flex-wrap gap-1.5 mb-3" dir="rtl">
              {tags.slice(0, 3).map((tag) => (
                <Badge key={tag.id} variant="secondary" className="text-xs">
                  {tag.name_fa || tag.name_en}
                </Badge>
              ))}
              {tags.length > 3 && (
                <Badge variant="outline" className="text-xs">
                  +{convertToPersianNumbers(tags.length - 3)}
                </Badge>
              )}
            </div>
          )}

          {/* Authors */}
          {authors && authors.length > 0 && (
            <div className="flex items-center gap-1 text-xs text-muted-foreground mb-2">
              <User className="h-3 w-3" />
              <span>{authors.slice(0, 2).join('، ')}</span>
              {authors.length > 2 && (
                <span>و {convertToPersianNumbers(authors.length - 2)} نفر دیگر</span>
              )}
            </div>
          )}
        </CardContent>

        <CardFooter className="px-4 py-3 border-t bg-muted/30 flex items-center justify-between">
          {/* Metadata */}
          <div className="flex items-center gap-4 text-xs text-muted-foreground">
            {read_time_minutes && (
              <span className="flex items-center gap-1">
                <Clock className="h-3 w-3" />
                {convertToPersianNumbers(read_time_minutes)} دقیقه
              </span>
            )}
            <span className="flex items-center gap-1">
              <Eye className="h-3 w-3" />
              {convertToPersianNumbers(view_count)}
            </span>
            {content_type !== 'full' && (
              <Badge variant="outline" className="text-xs">
                {content_type === 'summary' ? 'خلاصه' : 'چکیده'}
              </Badge>
            )}
            {is_paid && (
              <Badge variant="outline" className="text-xs text-yellow-600 border-yellow-600">
                پولی
              </Badge>
            )}
          </div>

          {/* Save Button */}
          {(onSave || onUnsave) && (
            <Button
              variant="ghost"
              size="icon"
              className="h-8 w-8"
              onClick={handleSaveClick}
              disabled={isSaving}
            >
              {isSaved ? (
                <BookmarkCheck className="h-4 w-4 text-primary" />
              ) : (
                <Bookmark className="h-4 w-4" />
              )}
            </Button>
          )}
        </CardFooter>
      </Link>
    </Card>
  );
}

/**
 * ReportCardSkeleton for loading states.
 */
export function ReportCardSkeleton() {
  return (
    <Card className="animate-pulse">
      <CardContent className="p-4">
        {/* Header skeleton */}
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2">
            <div className="w-6 h-6 bg-muted rounded" />
            <div className="h-4 w-24 bg-muted rounded" />
          </div>
          <div className="h-3 w-16 bg-muted rounded" />
        </div>

        {/* Title skeleton */}
        <div className="space-y-2 mb-3">
          <div className="h-5 w-full bg-muted rounded" />
          <div className="h-5 w-3/4 bg-muted rounded" />
        </div>

        {/* Summary skeleton */}
        <div className="space-y-2 mb-3">
          <div className="h-4 w-full bg-muted rounded" />
          <div className="h-4 w-full bg-muted rounded" />
          <div className="h-4 w-2/3 bg-muted rounded" />
        </div>

        {/* Tags skeleton */}
        <div className="flex gap-1.5">
          <div className="h-5 w-12 bg-muted rounded-full" />
          <div className="h-5 w-16 bg-muted rounded-full" />
          <div className="h-5 w-10 bg-muted rounded-full" />
        </div>
      </CardContent>

      <CardFooter className="px-4 py-3 border-t bg-muted/30">
        <div className="flex items-center gap-4">
          <div className="h-3 w-16 bg-muted rounded" />
          <div className="h-3 w-12 bg-muted rounded" />
        </div>
      </CardFooter>
    </Card>
  );
}

export default ReportCard;
