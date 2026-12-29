'use client';

import { useEffect, useState } from 'react';
import { Loader2 } from 'lucide-react';
import { useTranslations } from 'next-intl';
import { Button } from '@/components/ui/button';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Label } from '@/components/ui/label';
import { StorageLocationInput } from '@/components/storage-location-input';

interface SetLocationDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  count: number;
  pending: boolean;
  onSubmit: (location: string | null) => void;
}

export function SetLocationDialog({
  open,
  onOpenChange,
  count,
  pending,
  onSubmit,
}: SetLocationDialogProps) {
  const t = useTranslations('wardrobe.storageLocation');
  const tc = useTranslations('common');
  const [location, setLocation] = useState('');

  useEffect(() => {
    if (open) setLocation('');
  }, [open]);

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent>
        <form
          className="space-y-4"
          onSubmit={(e) => {
            e.preventDefault();
            onSubmit(location.trim() || null);
          }}
        >
          <DialogHeader>
            <DialogTitle>{t('title', { count })}</DialogTitle>
            <DialogDescription>{t('hint')}</DialogDescription>
          </DialogHeader>
          <div className="space-y-2">
            <Label htmlFor="bulk-storage-location">{t('label')}</Label>
            <StorageLocationInput
              id="bulk-storage-location"
              value={location}
              onChange={setLocation}
            />
          </div>
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => onOpenChange(false)}>
              {tc('cancel')}
            </Button>
            <Button type="submit" disabled={pending}>
              {pending && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
              {tc('save')}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
