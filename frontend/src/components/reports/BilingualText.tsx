'use client';

import { useState } from 'react';
import ReactMarkdown from 'react-markdown';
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
          <MarkdownContent text={availableText || ''} isRtl={isRtl} />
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
          <MarkdownContent text={primaryText || ''} isRtl={primaryLang === 'fa'} />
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
            <MarkdownContent text={secondaryText || ''} isRtl={primaryLang !== 'fa'} />
          ) : (
            secondaryText
          )}
        </div>
      )}
    </div>
  );
}

/**
 * Renders markdown content with proper heading, bold, list, and image support.
 */
function MarkdownContent({ text, isRtl }: { text: string; isRtl: boolean }) {
  return (
    <div className={cn(isRtl && 'prose-rtl')}>
      <ReactMarkdown
        components={{
          h1: ({ children }) => (
            <h1 className="text-2xl font-bold mt-8 mb-4 font-vazir">{children}</h1>
          ),
          h2: ({ children }) => (
            <h2 className="text-xl font-bold mt-7 mb-3 font-vazir">{children}</h2>
          ),
          h3: ({ children }) => (
            <h3 className="text-lg font-semibold mt-6 mb-2 font-vazir">{children}</h3>
          ),
          h4: ({ children }) => (
            <h4 className="text-base font-semibold mt-5 mb-2 font-vazir">{children}</h4>
          ),
          img: ({ src, alt }) => (
            <figure className="my-6">
              {/* eslint-disable-next-line @next/next/no-img-element -- Article figures load directly to avoid proxying third-party images. */}
              <img
                src={src}
                alt={alt || ''}
                className="rounded-lg max-w-full h-auto mx-auto"
                loading="lazy"
                referrerPolicy="no-referrer"
              />
              {alt && (
                <figcaption className="text-center text-sm text-muted-foreground mt-2">
                  {alt}
                </figcaption>
              )}
            </figure>
          ),
          p: ({ children }) => <p className="mb-4">{children}</p>,
          blockquote: ({ children }) => (
            <blockquote className="border-r-4 border-primary/30 pr-4 my-4 text-muted-foreground italic">
              {children}
            </blockquote>
          ),
        }}
      >
        {text}
      </ReactMarkdown>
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

export default BilingualText;
