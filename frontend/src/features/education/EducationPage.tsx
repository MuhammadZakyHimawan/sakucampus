import { useCallback, useEffect, useMemo, useState } from 'react';
import { SearchX } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/Card';
import { EmptyState } from '@/components/ui/EmptyState';
import { ErrorState } from '@/components/ui/ErrorState';
import { Input } from '@/components/ui/Input';
import { LoadingState } from '@/components/ui/LoadingState';
import { PageHeader } from '@/components/ui/PageHeader';
import { Select } from '@/components/ui/Select';
import {
  ALL_EDUCATION_CATEGORIES,
  filterEducationArticles,
  getEducationArticles,
  getEducationCategories,
} from '@/services/education.service';
import type { EducationArticle } from '@/types';
import { ArticleCard } from './components/ArticleCard';

export function EducationPage() {
  const [articles, setArticles] = useState<EducationArticle[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [query, setQuery] = useState('');
  const [tag, setTag] = useState(ALL_EDUCATION_CATEGORIES);

  const loadArticles = useCallback(async () => {
    setIsLoading(true);

    try {
      const data = await getEducationArticles();
      setArticles(data);
      setError(null);
    } catch (loadError) {
      setError(
        loadError instanceof Error
          ? loadError.message
          : 'Materi edukasi gagal dimuat.',
      );
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadArticles();
  }, [loadArticles]);

  const tags = useMemo(() => getEducationCategories(articles), [articles]);

  const filteredArticles = useMemo(
    () => filterEducationArticles(articles, { query, category: tag }),
    [articles, query, tag],
  );

  const hasActiveFilters =
    query.trim().length > 0 || tag !== ALL_EDUCATION_CATEGORIES;

  const resetFilters = () => {
    setQuery('');
    setTag(ALL_EDUCATION_CATEGORIES);
  };

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title="Edukasi"
        description="Materi literasi keuangan sederhana untuk membantu mengelola uang saku."
      />

      <Card>
        <CardHeader>
          <div>
            <CardTitle>Jelajahi materi</CardTitle>
            <CardDescription>
              Cari artikel berdasarkan judul atau pilih tag yang ingin
              dipelajari.
            </CardDescription>
          </div>
          {hasActiveFilters ? (
            <Button variant="outline" size="sm" onClick={resetFilters}>
              Reset filter
            </Button>
          ) : null}
        </CardHeader>
        <CardContent>
          <div className="grid gap-4 sm:grid-cols-2">
            <Input
              label="Cari materi"
              type="search"
              placeholder="Misalnya: dana darurat"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
            />
            <Select
              label="Tag"
              value={tag}
              onChange={(event) => setTag(event.target.value)}
            >
              {tags.map((option) => (
                <option key={option} value={option}>
                  {option}
                </option>
              ))}
            </Select>
          </div>
        </CardContent>
      </Card>

      {isLoading ? (
        <Card>
          <LoadingState message="Memuat materi edukasi..." />
        </Card>
      ) : error ? (
        <Card>
          <ErrorState
            title="Materi gagal dimuat"
            message={error}
            onRetry={() => {
              void loadArticles();
            }}
          />
        </Card>
      ) : filteredArticles.length === 0 ? (
        <Card>
          <EmptyState
            icon={SearchX}
            title="Materi tidak ditemukan"
            description="Coba kata kunci lain atau pilih tag yang berbeda."
            action={
              <Button variant="outline" size="sm" onClick={resetFilters}>
                Reset filter
              </Button>
            }
          />
        </Card>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {filteredArticles.map((article) => (
            <ArticleCard key={article.id} article={article} />
          ))}
        </div>
      )}
    </div>
  );
}
