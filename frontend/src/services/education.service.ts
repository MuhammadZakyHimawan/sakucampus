import { isMockApiEnabled, STORAGE_KEYS } from '@/lib/config';
import { mockEducationArticles } from '@/mocks/education';
import type { EducationArticle, EducationArticleInput } from '@/types';
import { apiRequest } from './api-client';
import { createId } from './data-store';
import { readJson, writeJson } from './local-storage';

const MOCK_DELAY = 250;

export const ALL_EDUCATION_CATEGORIES = 'Semua';

export interface EducationFilter {
  query?: string;
  category?: string;
}

function wait(milliseconds: number): Promise<void> {
  return new Promise((resolve) => {
    window.setTimeout(resolve, milliseconds);
  });
}

function cloneArticle(article: EducationArticle): EducationArticle {
  return { ...article, tags: [...article.tags] };
}

function isStringOrNullish(
  value: unknown,
): value is string | null | undefined {
  return value === undefined || value === null || typeof value === 'string';
}

function isEducationArticle(value: unknown): value is EducationArticle {
  if (typeof value !== 'object' || value === null) {
    return false;
  }

  const candidate = value as Partial<EducationArticle>;

  return (
    typeof candidate.id === 'string' &&
    typeof candidate.title === 'string' &&
    typeof candidate.linkUrl === 'string' &&
    isStringOrNullish(candidate.imageUrl) &&
    Array.isArray(candidate.tags) &&
    candidate.tags.every((tag) => typeof tag === 'string') &&
    typeof candidate.isPublished === 'boolean' &&
    isStringOrNullish(candidate.publishedAt) &&
    typeof candidate.createdAt === 'string'
  );
}

function isEducationArticleList(value: unknown): value is EducationArticle[] {
  return Array.isArray(value) && value.every(isEducationArticle);
}

function createDefaultArticles(): EducationArticle[] {
  return mockEducationArticles.map(cloneArticle);
}

function loadArticles(): EducationArticle[] {
  return readJson(
    STORAGE_KEYS.education,
    isEducationArticleList,
    createDefaultArticles,
  );
}

function saveArticles(articles: EducationArticle[]): void {
  writeJson(STORAGE_KEYS.education, articles);
}

function normalizeTags(tags: string[]): string[] {
  return Array.from(
    new Set(
      tags
        .map((tag) => tag.trim())
        .filter((tag) => tag.length > 0),
    ),
  );
}

function validateArticleInput(input: EducationArticleInput): void {
  if (!input.title.trim()) {
    throw new Error('Judul artikel wajib diisi.');
  }

  if (!input.linkUrl.trim()) {
    throw new Error('Tautan artikel wajib diisi.');
  }
}

function toRequestBody(input: EducationArticleInput) {
  return {
    title: input.title.trim(),
    linkUrl: input.linkUrl.trim(),
    imageUrl: input.imageUrl?.trim() ? input.imageUrl.trim() : null,
    tags: normalizeTags(input.tags),
    isPublished: input.isPublished,
  };
}

export function filterEducationArticles(
  articles: EducationArticle[],
  filter: EducationFilter,
): EducationArticle[] {
  const query = filter.query?.trim().toLowerCase() ?? '';
  const category =
    filter.category && filter.category !== ALL_EDUCATION_CATEGORIES
      ? filter.category
      : null;

  return articles.filter((article) => {
    const tags = article.tags ?? [];
    const matchesCategory = category ? tags.includes(category) : true;
    const haystack = `${article.title} ${tags.join(' ')}`.toLowerCase();
    const matchesQuery = query.length === 0 ? true : haystack.includes(query);

    return matchesCategory && matchesQuery;
  });
}

export function getEducationCategories(
  articles: EducationArticle[],
): string[] {
  return [
    ALL_EDUCATION_CATEGORIES,
    ...Array.from(new Set(articles.flatMap((article) => article.tags ?? []))),
  ];
}

export async function getEducationArticles(): Promise<EducationArticle[]> {
  if (!isMockApiEnabled()) {
    return apiRequest<EducationArticle[]>('/education/articles');
  }

  await wait(MOCK_DELAY);

  return loadArticles()
    .filter((article) => article.isPublished)
    .map(cloneArticle);
}

export async function getEducationArticleById(
  id: string,
): Promise<EducationArticle | null> {
  const articles = await getEducationArticles();

  return articles.find((article) => article.id === id) ?? null;
}

export async function getAdminEducationArticles(): Promise<EducationArticle[]> {
  if (!isMockApiEnabled()) {
    return apiRequest<EducationArticle[]>('/education/admin/articles');
  }

  await wait(MOCK_DELAY);

  return loadArticles().map(cloneArticle);
}

export async function createEducationArticle(
  input: EducationArticleInput,
): Promise<EducationArticle> {
  validateArticleInput(input);
  const body = toRequestBody(input);

  if (!isMockApiEnabled()) {
    return apiRequest<EducationArticle>('/education/admin/articles', {
      method: 'POST',
      body,
    });
  }

  await wait(MOCK_DELAY);

  const now = new Date().toISOString();
  const created: EducationArticle = {
    id: createId('edu'),
    ...body,
    publishedAt: body.isPublished ? now : null,
    createdAt: now,
  };
  saveArticles([...loadArticles(), created]);

  return cloneArticle(created);
}

export async function updateEducationArticle(
  id: string,
  input: EducationArticleInput,
): Promise<EducationArticle> {
  validateArticleInput(input);
  const body = toRequestBody(input);

  if (!isMockApiEnabled()) {
    return apiRequest<EducationArticle>(`/education/admin/articles/${id}`, {
      method: 'PATCH',
      body,
    });
  }

  await wait(MOCK_DELAY);

  const articles = loadArticles();
  const index = articles.findIndex((article) => article.id === id);

  if (index === -1) {
    throw new Error('Artikel tidak ditemukan.');
  }

  const previous = articles[index];
  const updated: EducationArticle = {
    ...previous,
    ...body,
    publishedAt: body.isPublished
      ? (previous.publishedAt ?? new Date().toISOString())
      : null,
  };
  const nextArticles = [...articles];
  nextArticles[index] = updated;
  saveArticles(nextArticles);

  return cloneArticle(updated);
}

export async function deleteEducationArticle(id: string): Promise<void> {
  if (!isMockApiEnabled()) {
    await apiRequest<void>(`/education/admin/articles/${id}`, {
      method: 'DELETE',
    });
    return;
  }

  await wait(MOCK_DELAY);

  const articles = loadArticles();
  const nextArticles = articles.filter((article) => article.id !== id);

  if (nextArticles.length === articles.length) {
    throw new Error('Artikel tidak ditemukan.');
  }

  saveArticles(nextArticles);
}
