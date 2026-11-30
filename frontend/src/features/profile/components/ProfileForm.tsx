import { useRef, useState } from 'react';
import type { ChangeEvent } from 'react';
import { zodResolver } from '@hookform/resolvers/zod';
import { useForm } from 'react-hook-form';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { isMockApiEnabled } from '@/lib/config';
import type { User } from '@/types';
import { profileSchema } from '../schemas';
import type { ProfileFormValues } from '../schemas';

export interface ProfileFormProps {
  user: User;
  onSubmit: (values: ProfileFormValues) => void | Promise<void>;
}

const MAX_AVATAR_SIZE = 2 * 1024 * 1024;

export function ProfileForm({ user, onSubmit }: ProfileFormProps) {
  const isMock = isMockApiEnabled();
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [avatarError, setAvatarError] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    watch,
    setValue,
    formState: { errors, isSubmitting, isDirty },
  } = useForm<ProfileFormValues>({
    resolver: zodResolver(profileSchema),
    defaultValues: {
      name: user.name,
      email: user.email,
      avatarUrl: user.avatarUrl ?? '',
    },
  });

  const avatarUrl = watch('avatarUrl');

  const handleAvatarChange = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    event.target.value = '';

    if (!file) {
      return;
    }

    if (!file.type.startsWith('image/')) {
      setAvatarError('File harus berupa gambar.');
      return;
    }

    if (file.size > MAX_AVATAR_SIZE) {
      setAvatarError('Ukuran gambar maksimal 2MB.');
      return;
    }

    setAvatarError(null);

    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result === 'string') {
        setValue('avatarUrl', reader.result, {
          shouldDirty: true,
          shouldValidate: true,
        });
      }
    };
    reader.onerror = () => {
      setAvatarError('Gambar gagal dibaca. Silakan coba lagi.');
    };
    reader.readAsDataURL(file);
  };

  return (
    <form
      onSubmit={handleSubmit(onSubmit)}
      className="flex flex-col gap-4"
      noValidate
    >
      {avatarUrl ? (
        <img
          src={avatarUrl}
          alt="Pratinjau avatar"
          className="h-16 w-16 rounded-full border border-border object-cover"
        />
      ) : null}
      <div className="flex flex-col gap-2">
        <input
          ref={fileInputRef}
          type="file"
          accept="image/*"
          className="hidden"
          onChange={handleAvatarChange}
          aria-label="Unggah foto profil"
        />
        <div className="flex flex-wrap items-center gap-2">
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => fileInputRef.current?.click()}
          >
            Unggah Foto
          </Button>
          <span className="text-xs text-ink-secondary">
            Format gambar maksimal 2MB.
          </span>
        </div>
        {avatarError ? (
          <p className="text-xs font-medium text-danger" role="alert">
            {avatarError}
          </p>
        ) : null}
      </div>
      <Input
        label="Nama"
        autoComplete="name"
        error={errors.name?.message}
        {...register('name')}
      />
      <Input
        label="Email"
        type="email"
        autoComplete="email"
        hint={
          isMock
            ? 'Email pada profil demo tidak mengubah kredensial login.'
            : 'Digunakan sebagai email login akun SakuCampus.'
        }
        error={errors.email?.message}
        {...register('email')}
      />
      <Input
        label="URL Avatar (opsional)"
        type="url"
        placeholder="https://contoh.com/foto.jpg"
        hint="Gunakan tautan gambar yang dapat diakses publik."
        error={errors.avatarUrl?.message}
        {...register('avatarUrl')}
      />
      <div className="flex justify-end">
        <Button type="submit" isLoading={isSubmitting} disabled={!isDirty}>
          Simpan Perubahan
        </Button>
      </div>
    </form>
  );
}
