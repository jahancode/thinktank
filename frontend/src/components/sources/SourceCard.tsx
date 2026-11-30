'use client';

import Link from 'next/link';
import Image from 'next/image';
import { ExternalLink, Globe, Clock } from 'lucide-react';
import { Card, CardContent, CardHeader } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Skeleton } from '@/components/ui/skeleton';
import { CATEGORY_LABELS } from '@/lib/hooks/useSources';
import type { SourceResponse } from '@/types/api';
import { formatDistanceToNow } from 'date-fns';
import { faIR } from 'date-fns/locale';

interface SourceCardProps {
  source: SourceResponse;
}

/**
 * Card component for displaying a think tank source.
 */
export function SourceCard({ source }: SourceCardProps) {
  const categoryLabel = source.category
    ? CATEGORY_LABELS[source.category] || source.category
    : null;

  const lastCrawled = source.last_crawled_at
    ? formatDistanceToNow(new Date(source.last_crawled_at), {
        addSuffix: true,
        locale: faIR,
      })
    : null;

  return (
    <Link href={`/dashboard/sources/${source.slug}`}>
      <Card className="group h-full hover:shadow-md transition-shadow cursor-pointer">
        <CardHeader className="pb-3">
          <div className="flex items-start gap-3">
            {/* Logo */}
            <div className="relative w-12 h-12 rounded-lg overflow-hidden bg-muted flex-shrink-0">
              {source.logo_url ? (
                <Image
                  unoptimized
                  src={source.logo_url}
                  alt={source.name}
                  fill
                  className="object-contain"
                />
              ) : (
                <div className="w-full h-full flex items-center justify-center text-muted-foreground">
                  <Globe className="w-6 h-6" />
                </div>
              )}
            </div>

            {/* Name and Category */}
            <div className="flex-1 min-w-0">
              <h3 className="font-semibold text-lg truncate group-hover:text-primary transition-colors">
                {source.name}
              </h3>
              {categoryLabel && (
                <Badge variant="secondary" className="mt-1">
                  {categoryLabel}
                </Badge>
              )}
            </div>
          </div>
        </CardHeader>

        <CardContent className="pt-0">
          {/* Description */}
          {source.description && (
            <p className="text-sm text-muted-foreground line-clamp-2 mb-3">
              {source.description}
            </p>
          )}

          {/* Metadata */}
          <div className="flex items-center justify-between text-xs text-muted-foreground">
            {/* Country */}
            {source.country && (
              <span className="flex items-center gap-1">
                <Globe className="w-3 h-3" />
                {source.country}
              </span>
            )}

            {/* Last Crawled */}
            {lastCrawled && (
              <span className="flex items-center gap-1">
                <Clock className="w-3 h-3" />
                {lastCrawled}
              </span>
            )}
          </div>

          {/* External Link */}
          <div className="mt-3 flex items-center text-xs text-muted-foreground">
            <ExternalLink className="w-3 h-3 ml-1" />
            <span className="truncate">{source.base_url}</span>
          </div>
        </CardContent>
      </Card>
    </Link>
  );
}

/**
 * Skeleton loader for SourceCard.
 */
export function SourceCardSkeleton() {
  return (
    <Card className="h-full">
      <CardHeader className="pb-3">
        <div className="flex items-start gap-3">
          <Skeleton className="w-12 h-12 rounded-lg" />
          <div className="flex-1">
            <Skeleton className="h-5 w-3/4 mb-2" />
            <Skeleton className="h-5 w-20" />
          </div>
        </div>
      </CardHeader>
      <CardContent className="pt-0">
        <Skeleton className="h-4 w-full mb-2" />
        <Skeleton className="h-4 w-2/3 mb-3" />
        <div className="flex justify-between">
          <Skeleton className="h-3 w-16" />
          <Skeleton className="h-3 w-24" />
        </div>
      </CardContent>
    </Card>
  );
}
