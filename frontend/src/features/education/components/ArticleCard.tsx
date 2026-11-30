import { CalendarDays, ExternalLink } from 'lucide-react';
import { Badge } from '@/components/ui/Badge';
import { Card } from '@/components/ui/Card';
import type { EducationArticle } from '@/types';
import { formatDate } from '@/utils/date';

export interface ArticleCardProps {
  article: EducationArticle;
}

export function ArticleCard({ article }: ArticleCardProps) {
  const publishedDate = article.publishedAt ?? article.createdAt;

  return (
    <Card className="flex h-full flex-col overflow-hidden">
      {article.imageUrl ? (
        <img
          src={article.imageUrl}
          alt={`Gambar artikel ${article.title}`}
          className="h-40 w-full object-cover"
          loading="lazy"
        />
      ) : null}
      <div className="flex flex-1 flex-col gap-3 p-5">
        <div className="flex flex-wrap gap-1.5">
          {article.tags.map((tag) => (
            <Badge key={tag} variant="info">
              {tag}
            </Badge>
          ))}
        </div>

        <h2 className="text-base font-semibold text-ink">{article.title}</h2>
        <p className="flex items-center gap-1.5 text-xs text-ink-secondary">
          <CalendarDays className="h-3.5 w-3.5" aria-hidden="true" />
          Diterbitkan {formatDate(publishedDate)}
        </p>

        <a
          href={article.linkUrl}
          target="_blank"
          rel="noopener noreferrer"
          className="mt-auto inline-flex h-9 w-fit items-center gap-2 rounded-lg px-3 text-xs font-semibold text-primary transition-colors hover:bg-primary-light"
          aria-label={`Baca artikel ${article.title} di tab baru`}
        >
          Baca artikel
          <ExternalLink className="h-4 w-4" aria-hidden="true" />
        </a>
      </div>
    </Card>
  );
}
