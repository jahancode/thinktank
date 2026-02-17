'use client';

import { useState } from 'react';
import { ChevronDown, ChevronUp, Languages } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { cn } from '@/lib/utils/cn';

interface BilingualTextProps {
  textEn?: string | null;
  textFa?: string | null;
  showBoth?: boolean;
  primaryLang?: 'en' | 'fa';
  className?: string;
  variant?: 'title' | 'summary' | 'content';
}

/**
 * BilingualText component for displaying Persian (RTL) and English (LTR) content.
 * Supports toggling between languages and showing both simultaneously.
 */
export function BilingualText({
  textEn,
  textFa,
  showBoth = false,
  primaryLang = 'fa',
  className,
  variant = 'content',
}: BilingualTextProps) {
  const [expanded, setExpanded] = useState(showBoth);
  const [currentLang, setCurrentLang] = useState<'en' | 'fa'>(primaryLang);

  // Determine what content to show
  const hasBothLanguages = !!textEn && !!textFa;
  const primaryText = primaryLang === 'fa' ? textFa : textEn;
  const secondaryText = primaryLang === 'fa' ? textEn : textFa;

  // Style variants
  const variantStyles = {
    title: 'text-xl md:text-2xl font-bold leading-relaxed',
    summary: 'text-base md:text-lg leading-relaxed text-muted-foreground',
    content: 'text-base leading-loose prose prose-lg max-w-none',
  };

  // If only one language is available, show it
  if (!hasBothLanguages) {
    const availableText = textFa || textEn;
    const isRtl = !!textFa;

    return (
      <div
        dir={isRtl ? 'rtl' : 'ltr'}
        lang={isRtl ? 'fa' : 'en'}
        className={cn(
          variantStyles[variant],
          isRtl ? 'font-vazir text-right' : 'text-left',
          className
        )}
      >
        {variant === 'content' ? (
          <div
            dangerouslySetInnerHTML={{ __html: formatContent(availableText || '') }}
            className={cn(isRtl && 'prose-rtl')}
          />
        ) : (
          availableText
        )}
      </div>
    );
  }

  // Both languages available - show toggle
  return (
    <div className={cn('space-y-4', className)}>
      {/* Primary text (Persian by default) */}
      <div
        dir={primaryLang === 'fa' ? 'rtl' : 'ltr'}
        lang={primaryLang}
        className={cn(
          variantStyles[variant],
          primaryLang === 'fa' ? 'font-vazir text-right' : 'text-left'
        )}
      >
        {variant === 'content' ? (
          <div
            dangerouslySetInnerHTML={{ __html: formatContent(primaryText || '') }}
            className={cn(primaryLang === 'fa' && 'prose-rtl')}
          />
        ) : (
          primaryText
        )}
      </div>

      {/* Toggle button */}
      <div className="flex items-center gap-2">
        <Button
          variant="outline"
          size="sm"
          onClick={() => setExpanded(!expanded)}
          className="gap-2"
        >
          <Languages className="h-4 w-4" />
          {expanded ? (
            <>
              {primaryLang === 'fa' ? 'پنهان کردن متن انگلیسی' : 'Hide Persian text'}
              <ChevronUp className="h-4 w-4" />
            </>
          ) : (
            <>
              {primaryLang === 'fa' ? 'نمایش متن انگلیسی' : 'Show Persian text'}
              <ChevronDown className="h-4 w-4" />
            </>
          )}
        </Button>
      </div>

      {/* Secondary text (English by default) - collapsible */}
      {expanded && (
        <div
          dir={primaryLang === 'fa' ? 'ltr' : 'rtl'}
          lang={primaryLang === 'fa' ? 'en' : 'fa'}
          className={cn(
            variantStyles[variant],
            'pt-4 border-t',
            primaryLang === 'fa'
              ? 'text-left text-muted-foreground'
              : 'font-vazir text-right text-muted-foreground'
          )}
        >
          {variant === 'content' ? (
            <div
              dangerouslySetInnerHTML={{ __html: formatContent(secondaryText || '') }}
              className={cn(primaryLang !== 'fa' && 'prose-rtl')}
            />
          ) : (
            secondaryText
          )}
        </div>
      )}
    </div>
  );
}

/**
 * Simple bilingual title display without toggle.
 */
export function BilingualTitle({
  textEn,
  textFa,
  className,
}: {
  textEn?: string | null;
  textFa?: string | null;
  className?: string;
}) {
  return (
    <div className={cn('space-y-1', className)}>
      {textFa && (
        <h1
          dir="rtl"
          lang="fa"
          className="text-xl md:text-2xl font-bold font-vazir text-right leading-relaxed"
        >
          {textFa}
        </h1>
      )}
      {textEn && (
        <h2
          dir="ltr"
          lang="en"
          className="text-sm md:text-base text-muted-foreground text-left"
        >
          {textEn}
        </h2>
      )}
    </div>
  );
}

/**
 * Format content text with proper paragraphs, line breaks, and inline images.
 * Supports markdown-style images: ![alt](src)
 */
function formatContent(text: string): string {
  if (!text) return '';

  // Convert double newlines to paragraphs
  const paragraphs = text.split(/\n\n+/);

  return paragraphs
    .map((p) => {
      const trimmed = p.trim();

      // Check if this paragraph is entirely a markdown image: ![alt](src)
      const imgOnlyMatch = trimmed.match(/^!\[([^\]]*)\]\(([^)]+)\)$/);
      if (imgOnlyMatch) {
        const alt = imgOnlyMatch[1];
        const src = imgOnlyMatch[2];
        return `<figure class="my-6"><img src="${src}" alt="${alt}" class="rounded-lg max-w-full h-auto mx-auto" loading="lazy" />${alt ? `<figcaption class="text-center text-sm text-muted-foreground mt-2">${alt}</figcaption>` : ''}</figure>`;
      }

      // Replace inline markdown images within text: ![alt](src)
      const withImages = trimmed.replace(
        /!\[([^\]]*)\]\(([^)]+)\)/g,
        (_match, alt: string, src: string) =>
          `</p><figure class="my-6"><img src="${src}" alt="${alt}" class="rounded-lg max-w-full h-auto mx-auto" loading="lazy" />${alt ? `<figcaption class="text-center text-sm text-muted-foreground mt-2">${alt}</figcaption>` : ''}</figure><p>`
      );

      // Convert single newlines to <br>
      const withBreaks = withImages.replace(/\n/g, '<br>');
      return `<p>${withBreaks}</p>`;
    })
    .join('\n');
}

export default BilingualText;
