'use client';

import { useState } from 'react';
import Image from 'next/image';
import Link from 'next/link';
import {
  Bookmark,
  BookmarkCheck,
  Share2,
  Download,
  ExternalLink,
  Calendar,
  Clock,
  Eye,
  User,
  ArrowRight,
  Loader2,
  RefreshCw,
  Languages,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { Separator } from '@/components/ui/separator';
import { BilingualText, BilingualTitle } from './BilingualText';
import { cn } from '@/lib/utils/cn';
import { formatDate, convertToPersianNumbers } from '@/lib/utils/date';
import type { ReportResponse, TranslationModel } from '@/types/api';

interface ReportDetailProps {
  report: ReportResponse;
  onSave?: () => void;
  onUnsave?: () => void;
  onDownloadPdf?: () => void;
  onFetchContent?: () => void;
  onTranslate?: (model?: string) => void;
  availableModels?: TranslationModel[];
  isSaved?: boolean;
  isSaving?: boolean;
  isDownloading?: boolean;
  isFetchingContent?: boolean;
  isTranslating?: boolean;
  className?: string;
}

/**
 * ReportDetail component for displaying full report content.
 * Shows bilingual title and content with language toggle.
 */
export function ReportDetail({
  report,
  onSave,
  onUnsave,
  onDownloadPdf,
  onFetchContent,
  onTranslate,
  availableModels,
  isSaved = false,
  isSaving = false,
  isDownloading = false,
  isFetchingContent = false,
  isTranslating = false,
  className,
}: ReportDetailProps) {
  const [selectedModel, setSelectedModel] = useState<string>('');

  const {
    title_en,
    title_fa,
    content_en,
    content_fa,
    summary_en,
    summary_fa,
    source,
    authors,
    published_at,
    original_url,
    read_time_minutes,
    view_count,
    save_count,
    share_count,
    tags,
    content_type,
    article_type,
    is_paid,
    pdf_path,
    status,
  } = report;

  const handleShare = async () => {
    if (navigator.share) {
      try {
        await navigator.share({
          title: title_fa || title_en,
          url: window.location.href,
        });
      } catch (error) {
        // User cancelled or error
      }
    } else {
      // Fallback: copy to clipboard
      navigator.clipboard.writeText(window.location.href);
    }
  };

  const handleSaveClick = () => {
    if (isSaved && onUnsave) {
      onUnsave();
    } else if (onSave) {
      onSave();
    }
  };

  return (
    <article className={cn('max-w-4xl mx-auto', className)} dir="rtl">
      {/* Back Button */}
      <Link
        href="/dashboard/reports"
        className="inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground mb-6"
      >
        <ArrowRight className="h-4 w-4" />
        بازگشت به لیست گزارش‌ها
      </Link>

      {/* Source Header */}
      <div className="flex items-center gap-3 mb-4">
        {source?.logo_url ? (
          <Image
            src={source.logo_url}
            alt={source.name}
            width={40}
            height={40}
            className="rounded"
          />
        ) : (
          <div className="w-10 h-10 bg-muted rounded flex items-center justify-center text-lg font-bold">
            {source?.name?.charAt(0) || '?'}
          </div>
        )}
        <div>
          <span className="font-medium">{source?.name || 'Unknown Source'}</span>
          {source?.country && (
            <span className="text-sm text-muted-foreground mr-2">
              ({source.country})
            </span>
          )}
        </div>
      </div>

      {/* Title */}
      <BilingualTitle
        textFa={title_fa}
        textEn={title_en}
        className="mb-4"
      />

      {/* Metadata Bar */}
      <div className="flex flex-wrap items-center gap-4 text-sm text-muted-foreground mb-6">
        {article_type && article_type !== 'article' && (
          <Badge className="bg-blue-100 text-blue-800 hover:bg-blue-100 border-blue-200">
            {{ event: 'رویداد', podcast: 'پادکست', video: 'ویدیو', commentary: 'دیدگاه' }[article_type] || article_type}
          </Badge>
        )}
        {published_at && (
          <span className="flex items-center gap-1.5">
            <Calendar className="h-4 w-4" />
            {formatDate(published_at)}
          </span>
        )}
        {read_time_minutes && (
          <span className="flex items-center gap-1.5">
            <Clock className="h-4 w-4" />
            {convertToPersianNumbers(read_time_minutes)} دقیقه مطالعه
          </span>
        )}
        <span className="flex items-center gap-1.5">
          <Eye className="h-4 w-4" />
          {convertToPersianNumbers(view_count)} بازدید
        </span>
        {content_type !== 'full' && (
          <Badge variant="outline">
            {content_type === 'summary' ? 'فقط خلاصه' : 'چکیده'}
          </Badge>
        )}
        {is_paid && (
          <Badge variant="outline" className="text-yellow-600 border-yellow-600">
            محتوای پولی
          </Badge>
        )}
        {status !== 'translated' && (
          <Badge variant="secondary">
            {status === 'pending' ? 'در انتظار ترجمه' :
             status === 'processing' ? 'در حال ترجمه' :
             status === 'failed' ? 'خطا در ترجمه' : status}
          </Badge>
        )}
      </div>

      {/* Authors */}
      {authors && authors.length > 0 && (
        <div className="flex items-center gap-2 mb-6">
          <User className="h-4 w-4 text-muted-foreground" />
          <span className="text-sm">
            نویسنده{authors.length > 1 ? 'ها' : ''}: {authors.join('، ')}
          </span>
        </div>
      )}

      {/* Tags */}
      {tags && tags.length > 0 && (
        <div className="flex flex-wrap gap-2 mb-6">
          {tags.map((tag) => (
            <Link
              key={tag.id}
              href={`/dashboard/reports?tag_slug=${tag.slug}`}
            >
              <Badge variant="secondary" className="hover:bg-secondary/80 cursor-pointer">
                {tag.name_fa || tag.name_en}
              </Badge>
            </Link>
          ))}
        </div>
      )}

      {/* Action Buttons */}
      <div className="flex flex-wrap items-center gap-3 mb-8">
        <Button
          variant={isSaved ? 'default' : 'outline'}
          onClick={handleSaveClick}
          disabled={isSaving}
          className="gap-2"
        >
          {isSaving ? (
            <Loader2 className="h-4 w-4 animate-spin" />
          ) : isSaved ? (
            <BookmarkCheck className="h-4 w-4" />
          ) : (
            <Bookmark className="h-4 w-4" />
          )}
          {isSaved ? 'ذخیره شده' : 'ذخیره'}
        </Button>

        <Button variant="outline" onClick={handleShare} className="gap-2">
          <Share2 className="h-4 w-4" />
          اشتراک‌گذاری
        </Button>

        {onDownloadPdf && status === 'translated' && (
          <Button
            variant="outline"
            onClick={onDownloadPdf}
            disabled={isDownloading}
            className="gap-2"
          >
            {isDownloading ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Download className="h-4 w-4" />
            )}
            دانلود PDF
          </Button>
        )}

        {original_url && (
          <Button variant="ghost" asChild className="gap-2">
            <a href={original_url} target="_blank" rel="noopener noreferrer">
              <ExternalLink className="h-4 w-4" />
              منبع اصلی
            </a>
          </Button>
        )}

        {/* Fetch Full Text Button - shown when content is not full */}
        {onFetchContent && content_type !== 'full' && (
          <Button
            variant="outline"
            onClick={onFetchContent}
            disabled={isFetchingContent}
            className="gap-2 border-blue-300 text-blue-700 hover:bg-blue-50"
          >
            {isFetchingContent ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <RefreshCw className="h-4 w-4" />
            )}
            دریافت متن کامل
          </Button>
        )}
      </div>

      {/* Re-translate with Model Selector */}
      {onTranslate && availableModels && availableModels.length > 0 && (
        <div className="flex flex-wrap items-center gap-3 mb-8">
          <select
            value={selectedModel}
            onChange={(e) => setSelectedModel(e.target.value)}
            className="h-10 rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-2"
            dir="ltr"
          >
            <option value="">مدل پیش‌فرض</option>
            {availableModels.map((m) => (
              <option key={m.id} value={m.id}>
                {m.name}{m.free ? ' (رایگان)' : ''}
              </option>
            ))}
          </select>
          <Button
            variant="outline"
            onClick={() => onTranslate(selectedModel || undefined)}
            disabled={isTranslating}
            className="gap-2"
          >
            {isTranslating ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Languages className="h-4 w-4" />
            )}
            ترجمه مجدد
          </Button>
        </div>
      )}

      {/* Processing Status Banner */}
      {(status === 'pending' || status === 'processing' || isFetchingContent || isTranslating) && (
        <div className="flex items-center gap-3 p-4 mb-8 rounded-lg bg-blue-50 border border-blue-200 text-blue-800">
          <Loader2 className="h-5 w-5 animate-spin flex-shrink-0" />
          <div>
            <p className="font-medium font-vazir">
              {isFetchingContent ? 'در حال دریافت متن کامل...' :
               isTranslating ? 'در حال ترجمه...' :
               status === 'processing' ? 'در حال پردازش...' :
               'در انتظار پردازش...'}
            </p>
            <p className="text-sm text-blue-600">
              این صفحه به‌صورت خودکار به‌روز می‌شود.
            </p>
          </div>
        </div>
      )}

      <Separator className="mb-8" />

      {/* Summary */}
      {(summary_fa || summary_en) && (
        <section className="mb-8">
          <h2 className="text-lg font-semibold mb-4 font-vazir">خلاصه</h2>
          <div className="bg-muted/50 p-6 rounded-lg border">
            <BilingualText
              textFa={summary_fa}
              textEn={summary_en}
              variant="summary"
              showBoth={false}
            />
          </div>
        </section>
      )}

      {/* Main Content */}
      {(content_fa || content_en) && (
        <section className="mb-8">
          <h2 className="text-lg font-semibold mb-4 font-vazir">متن کامل</h2>
          <BilingualText
            textFa={content_fa}
            textEn={content_en}
            variant="content"
            showBoth={false}
          />
        </section>
      )}

      {/* Footer Stats */}
      <Separator className="my-8" />

      <footer className="flex items-center justify-between text-sm text-muted-foreground">
        <div className="flex items-center gap-4">
          <span className="flex items-center gap-1.5">
            <Eye className="h-4 w-4" />
            {convertToPersianNumbers(view_count)} بازدید
          </span>
          <span className="flex items-center gap-1.5">
            <Bookmark className="h-4 w-4" />
            {convertToPersianNumbers(save_count)} ذخیره
          </span>
          <span className="flex items-center gap-1.5">
            <Share2 className="h-4 w-4" />
            {convertToPersianNumbers(share_count)} اشتراک
          </span>
        </div>
      </footer>
    </article>
  );
}

/**
 * ReportDetailSkeleton for loading states.
 */
export function ReportDetailSkeleton() {
  return (
    <div className="max-w-4xl mx-auto animate-pulse" dir="rtl">
      {/* Back Button */}
      <div className="h-4 w-32 bg-muted rounded mb-6" />

      {/* Source Header */}
      <div className="flex items-center gap-3 mb-4">
        <div className="w-10 h-10 bg-muted rounded" />
        <div className="h-5 w-32 bg-muted rounded" />
      </div>

      {/* Title */}
      <div className="space-y-2 mb-4">
        <div className="h-8 w-full bg-muted rounded" />
        <div className="h-8 w-3/4 bg-muted rounded" />
        <div className="h-5 w-full bg-muted rounded mt-2" />
      </div>

      {/* Metadata */}
      <div className="flex gap-4 mb-6">
        <div className="h-4 w-24 bg-muted rounded" />
        <div className="h-4 w-20 bg-muted rounded" />
        <div className="h-4 w-16 bg-muted rounded" />
      </div>

      {/* Tags */}
      <div className="flex gap-2 mb-6">
        <div className="h-6 w-16 bg-muted rounded-full" />
        <div className="h-6 w-20 bg-muted rounded-full" />
        <div className="h-6 w-14 bg-muted rounded-full" />
      </div>

      {/* Actions */}
      <div className="flex gap-3 mb-8">
        <div className="h-10 w-24 bg-muted rounded" />
        <div className="h-10 w-28 bg-muted rounded" />
        <div className="h-10 w-24 bg-muted rounded" />
      </div>

      {/* Content */}
      <div className="h-px bg-muted mb-8" />

      <div className="space-y-3">
        {[...Array(8)].map((_, i) => (
          <div key={i} className="h-4 w-full bg-muted rounded" />
        ))}
        <div className="h-4 w-2/3 bg-muted rounded" />
      </div>
    </div>
  );
}

export default ReportDetail;
