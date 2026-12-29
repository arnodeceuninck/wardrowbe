'use client';

import { useId } from 'react';
import { useTranslations } from 'next-intl';
import { Input } from '@/components/ui/input';
import { useStorageLocations } from '@/lib/hooks/use-items';

interface StorageLocationInputProps {
  id: string;
  value: string;
  onChange: (value: string) => void;
}

// Free text, with the places already in use as suggestions so one closet keeps one spelling.
export function StorageLocationInput({ id, value, onChange }: StorageLocationInputProps) {
  const t = useTranslations('wardrobe.storageLocation');
  const listId = useId();
  const { data: locations } = useStorageLocations();

  return (
    <>
      <Input
        id={id}
        list={listId}
        maxLength={100}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={t('placeholder')}
      />
      <datalist id={listId}>
        {locations?.map(({ storage_location }) => (
          <option key={storage_location} value={storage_location} />
        ))}
      </datalist>
    </>
  );
}
