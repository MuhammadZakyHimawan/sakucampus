import { useCallback, useEffect, useState } from 'react';
import type { FormEvent } from 'react';
import { Link } from 'react-router-dom';
import {
  ExternalLink,
  FileText,
  Pencil,
  Plus,
  ShieldAlert,
  Trash2,
} from 'lucide-react';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Checkbox } from '@/components/ui/Checkbox';
import { ConfirmDialog } from '@/components/ui/ConfirmDialog';
import { EmptyState } from '@/components/ui/EmptyState';
import { ErrorState } from '@/components/ui/ErrorState';
import { Input } from '@/components/ui/Input';
import { LoadingState } from '@/components/ui/LoadingState';
import { Modal } from '@/components/ui/Modal';
import { PageHeader } from '@/components/ui/PageHeader';
import { useToast } from '@/components/ui/toast-context';
import { useAuth } from '@/features/auth/auth-context';
import {
  createEducationArticle,
  deleteEducationArticle,
  getAdminEducationArticles,
  updateEducationArticle,
} from '@/services/education.service';
import type { EducationArticle, EducationArticleInput } from '@/types';
import { formatDate } from '@/utils/date';

interface ArticleFormState {
  title: string;
  linkUrl: string;
  imageUrl: string;
  tags: string;
  isPublished: boolean;
}

const EMPTY_FORM: ArticleFormState = {
  title: '',
  linkUrl: '',
  imageUrl: '',
  tags: '',
  isPublished: true,
};

export function AdminCmsPage() {
  const { user } = useAuth();
  const { toast } = useToast();
  const [articles, setArticles] = useState<EducationArticle[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [formState, setFormState] = useState<{
    open: boolean;
    id: string | null;
  }>({ open: false, id: null });
  const [formValues, setFormValues] = useState<ArticleFormState>(EMPTY_FORM);
  const [formError, setFormError] = useState<string | null>(null);
  const [isSaving, setIsSaving] = useState(false);
  const [pendingDelete, setPendingDelete] = useState<EducationArticle | null>(
    null,
  );
  const [isDeleting, setIsDeleting] = useState(false);

  const loadArticles = useCallback(async () => {
    if (!user?.isAdmin) {
      return;
    }

    setIsLoading(true);

    try {
      const data = await getAdminEducationArticles();
      setArticles(data);
      setError(null);
    } catch (loadError) {
      setError(
        loadError instanceof Error
          ? loadError.message
          : 'Artikel edukasi gagal dimuat.',
      );
    } finally {
      setIsLoading(false);
    }
  }, [user?.isAdmin]);

  useEffect(() => {
    void loadArticles();
  }, [loadArticles]);

  if (!user?.isAdmin) {
    return (
      <div className="flex flex-col gap-6">
        <PageHeader
          title="CMS Edukasi"
          description="Kelola artikel edukasi SakuCampus."
        />
        <Card>
          <EmptyState
            icon={ShieldAlert}
            title="Akses terbatas"
            description="Halaman ini hanya tersedia untuk akun admin."
            action={
              <Link
                to="/dashboard"
                className="inline-flex h-11 items-center justify-center rounded-lg border border-border bg-surface px-4 text-sm font-semibold text-ink transition-colors hover:border-primary hover:text-primary"
              >
                Kembali ke dashboard
              </Link>
            }
          />
        </Card>
      </div>
    );
  }

  const openCreateForm = () => {
    setFormState({ open: true, id: null });
    setFormValues(EMPTY_FORM);
    setFormError(null);
  };

  const openEditForm = (article: EducationArticle) => {
    setFormState({ open: true, id: article.id });
    setFormValues({
      title: article.title,
      linkUrl: article.linkUrl,
      imageUrl: article.imageUrl ?? '',
      tags: article.tags.join(', '),
      isPublished: article.isPublished,
    });
    setFormError(null);
  };

  const closeForm = () => {
    setFormState({ open: false, id: null });
    setFormError(null);
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();

    const title = formValues.title.trim();
    const linkUrl = formValues.linkUrl.trim();

    if (title === '' || linkUrl === '') {
      setFormError('Judul dan tautan artikel wajib diisi.');
      return;
    }

    const input: EducationArticleInput = {
      title,
      linkUrl,
      imageUrl: formValues.imageUrl.trim() || undefined,
      tags: formValues.tags
        .split(',')
        .map((tag) => tag.trim())
        .filter((tag) => tag !== ''),
      isPublished: formValues.isPublished,
    };

    setIsSaving(true);

    try {
      if (formState.id) {
        await updateEducationArticle(formState.id, input);
        toast({
          title: 'Artikel diperbarui',
          description: `Artikel "${title}" telah disimpan.`,
          variant: 'success',
        });
      } else {
        await createEducationArticle(input);
        toast({
          title: 'Artikel ditambahkan',
          description: `Artikel "${title}" berhasil dibuat.`,
          variant: 'success',
        });
      }

      closeForm();
      await loadArticles();
    } catch (submitError) {
      toast({
        title: 'Gagal menyimpan artikel',
        description:
          submitError instanceof Error
            ? submitError.message
            : 'Silakan coba lagi.',
        variant: 'error',
      });
    } finally {
      setIsSaving(false);
    }
  };

  const handleDeleteConfirm = async () => {
    if (!pendingDelete) {
      return;
    }

    setIsDeleting(true);

    try {
      await deleteEducationArticle(pendingDelete.id);
      toast({
        title: 'Artikel dihapus',
        description: `Artikel "${pendingDelete.title}" telah dihapus.`,
        variant: 'success',
      });
      setPendingDelete(null);
      await loadArticles();
    } catch (deleteError) {
      toast({
        title: 'Gagal menghapus artikel',
        description:
          deleteError instanceof Error
            ? deleteError.message
            : 'Silakan coba lagi.',
        variant: 'error',
      });
    } finally {
      setIsDeleting(false);
    }
  };

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title="CMS Edukasi"
        description="Kelola artikel edukasi yang tampil pada halaman Edukasi."
        actions={
          <Button onClick={openCreateForm}>
            <Plus className="h-4 w-4" aria-hidden="true" />
            Tambah Artikel
          </Button>
        }
      />

      {isLoading ? (
        <Card>
          <LoadingState message="Memuat artikel edukasi..." />
        </Card>
      ) : error ? (
        <Card>
          <ErrorState
            title="Artikel gagal dimuat"
            message={error}
            onRetry={() => {
              void loadArticles();
            }}
          />
        </Card>
      ) : articles.length === 0 ? (
        <Card>
          <EmptyState
            icon={FileText}
            title="Belum ada artikel"
            description="Tambahkan artikel edukasi pertama untuk ditampilkan kepada pengguna."
            action={
              <Button onClick={openCreateForm}>
                <Plus className="h-4 w-4" aria-hidden="true" />
                Tambah artikel pertama
              </Button>
            }
          />
        </Card>
      ) : (
        <div className="grid gap-3">
          {articles.map((article) => (
            <Card
              key={article.id}
              className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between"
            >
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <p className="truncate font-semibold text-ink">
                    {article.title}
                  </p>
                  <Badge
                    variant={article.isPublished ? 'success' : 'neutral'}
                  >
                    {article.isPublished ? 'Diterbitkan' : 'Draft'}
                  </Badge>
                </div>
                <div className="mt-1.5 flex flex-wrap gap-1.5">
                  {article.tags.map((tag) => (
                    <Badge key={tag} variant="info">
                      {tag}
                    </Badge>
                  ))}
                </div>
                <p className="mt-1.5 text-xs text-ink-secondary">
                  Dibuat {formatDate(article.createdAt)}
                  {article.publishedAt
                    ? ` · Diterbitkan ${formatDate(article.publishedAt)}`
                    : ''}
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <a
                  href={article.linkUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex h-9 w-9 items-center justify-center rounded-lg border border-border text-ink-secondary transition-colors hover:border-primary hover:text-primary"
                  aria-label={`Buka tautan ${article.title}`}
                >
                  <ExternalLink className="h-4 w-4" aria-hidden="true" />
                </a>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => openEditForm(article)}
                >
                  <Pencil className="h-4 w-4" aria-hidden="true" />
                  Edit
                </Button>
                <Button
                  variant="danger"
                  size="sm"
                  onClick={() => setPendingDelete(article)}
                >
                  <Trash2 className="h-4 w-4" aria-hidden="true" />
                  Hapus
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}

      <Modal
        open={formState.open}
        onClose={closeForm}
        title={formState.id ? 'Edit Artikel' : 'Tambah Artikel'}
        description={
          formState.id
            ? 'Perbarui informasi dan status publikasi artikel.'
            : 'Buat artikel edukasi baru dengan tautan eksternal.'
        }
        size="lg"
      >
        <form onSubmit={handleSubmit} className="flex flex-col gap-4">
          <Input
            label="Judul Artikel"
            placeholder="cth. Mengatur Dana Darurat"
            value={formValues.title}
            onChange={(event) =>
              setFormValues((current) => ({
                ...current,
                title: event.target.value,
              }))
            }
          />
          <Input
            label="Tautan Artikel"
            type="url"
            placeholder="https://contoh.com/artikel"
            value={formValues.linkUrl}
            onChange={(event) =>
              setFormValues((current) => ({
                ...current,
                linkUrl: event.target.value,
              }))
            }
          />
          <Input
            label="URL Gambar (opsional)"
            type="url"
            placeholder="https://contoh.com/gambar.jpg"
            value={formValues.imageUrl}
            onChange={(event) =>
              setFormValues((current) => ({
                ...current,
                imageUrl: event.target.value,
              }))
            }
          />
          <Input
            label="Tag (pisahkan dengan koma)"
            placeholder="cth. dana darurat, uang saku"
            value={formValues.tags}
            onChange={(event) =>
              setFormValues((current) => ({
                ...current,
                tags: event.target.value,
              }))
            }
          />
          <Checkbox
            label="Publikasikan artikel"
            checked={formValues.isPublished}
            onChange={(event) =>
              setFormValues((current) => ({
                ...current,
                isPublished: event.target.checked,
              }))
            }
          />
          {formError ? (
            <p className="text-sm font-medium text-danger" role="alert">
              {formError}
            </p>
          ) : null}
          <div className="flex flex-col-reverse gap-2 sm:flex-row sm:justify-end">
            <Button
              type="button"
              variant="ghost"
              onClick={closeForm}
              disabled={isSaving}
            >
              Batal
            </Button>
            <Button type="submit" isLoading={isSaving}>
              {formState.id ? 'Simpan Perubahan' : 'Tambah Artikel'}
            </Button>
          </div>
        </form>
      </Modal>

      <ConfirmDialog
        open={pendingDelete !== null}
        onClose={() => setPendingDelete(null)}
        onConfirm={() => void handleDeleteConfirm()}
        title="Hapus Artikel"
        description={
          pendingDelete
            ? `Artikel "${pendingDelete.title}" akan dihapus dari CMS.`
            : ''
        }
        confirmLabel="Hapus Artikel"
        isLoading={isDeleting}
      />
    </div>
  );
}
