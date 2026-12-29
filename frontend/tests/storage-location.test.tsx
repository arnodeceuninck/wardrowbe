import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { NextIntlClientProvider } from 'next-intl'
import type { ReactNode } from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import WardrobePage from '@/app/dashboard/wardrobe/page'
import { AddItemDialog } from '@/components/add-item-dialog'
import { ItemDetailDialog } from '@/components/item-detail-dialog'
import { api } from '@/lib/api'
import type { Item } from '@/lib/types'
import { emptyApiGet } from './api-mocks'

const nav = vi.hoisted(() => ({ params: new URLSearchParams(), replace: vi.fn() }))

vi.unmock('next-intl')
vi.mock('next/navigation', () => ({
  useRouter: () => ({ push: vi.fn(), replace: nav.replace, prefetch: vi.fn(), back: vi.fn() }),
  usePathname: () => '/dashboard/wardrobe',
  useSearchParams: () => nav.params,
}))
vi.mock('@/lib/api', async (importOriginal) => ({
  ...(await importOriginal<typeof import('@/lib/api')>()),
  api: { get: vi.fn(), post: vi.fn(), patch: vi.fn(), delete: vi.fn() },
  setAccessToken: vi.fn(),
}))

const catalog = (namespace: string) =>
  JSON.parse(readFileSync(resolve(__dirname, '..', 'messages', 'en', `${namespace}.json`), 'utf8'))
const messages = Object.fromEntries(
  ['wardrobe', 'constants', 'common', 'errors'].map((ns) => [ns, catalog(ns)]),
)
const labels = messages.wardrobe.storageLocation

const item = {
  id: 'i1',
  type: 'shirt',
  name: 'Oxford',
  status: 'ready',
  storage_location: 'Attic',
  favorite: false,
  colors: [],
  tags: { colors: [], style: [], season: [] },
  additional_images: [],
  wear_count: 0,
  wears_since_wash: 0,
  effective_wash_interval: 3,
} as unknown as Item

function wrapper({ children }: { children: ReactNode }) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return (
    <QueryClientProvider client={client}>
      <NextIntlClientProvider locale="en" messages={messages} timeZone="UTC" onError={() => {}}>
        {children}
      </NextIntlClientProvider>
    </QueryClientProvider>
  )
}

const listParams = () =>
  vi
    .mocked(api.get)
    .mock.calls.filter(([path]) => path === '/items')
    .map(([, options]) => (options as { params: Record<string, string> }).params)

beforeEach(() => {
  nav.params = new URLSearchParams()
  nav.replace.mockReset()
  vi.mocked(api.post).mockReset()
  vi.mocked(api.patch).mockReset()
  vi.mocked(api.patch).mockResolvedValue(item)
  vi.mocked(api.get).mockReset()
  vi.mocked(api.get).mockImplementation(async (path: string) => {
    if (path === '/items') {
      return { items: [item], total: 1, page: 1, page_size: 20, has_more: false }
    }
    if (path === '/items/locations') return [{ storage_location: 'Attic', count: 1 }]
    if (path === '/preferences' || path === '/items/tagging-progress') return {}
    return emptyApiGet(path)
  })
})

describe('storage location of one item', () => {
  async function saveLocation(value: string) {
    render(<ItemDetailDialog item={item} open onOpenChange={() => {}} />, { wrapper })
    expect(screen.getByText('Attic')).toBeInTheDocument()
    fireEvent.click(screen.getByTitle(messages.wardrobe.itemDetail.actions.editItem))
    fireEvent.change(screen.getByLabelText(labels.label), { target: { value } })
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))
    await waitFor(() => expect(api.patch).toHaveBeenCalled())
    return vi.mocked(api.patch).mock.calls[0]
  }

  it('sends a new location on its own', async () => {
    expect(await saveLocation(' Hall ')).toEqual(['/items/i1', { storage_location: 'Hall' }])
  })

  it('clears the location with null, which undefined would not', async () => {
    expect(await saveLocation(' ')).toEqual(['/items/i1', { storage_location: null }])
  })

  it('suggests the places already in use when adding an item', async () => {
    render(<AddItemDialog open onOpenChange={() => {}} />, { wrapper })

    const input = screen.getByLabelText(labels.label) as HTMLInputElement
    await waitFor(() =>
      expect(Array.from(input.list!.options).map((o) => o.value)).toEqual(['Attic']),
    )
  })
})

describe('storage location in the wardrobe', () => {
  it.each([
    ['location=Box+1', { storage_location: 'Box 1' }],
    ['noLocation=true', { has_storage_location: 'false' }],
  ])('filters the list by ?%s', async (query, expected) => {
    nav.params = new URLSearchParams(query)
    render(<WardrobePage />, { wrapper })

    await waitFor(() => expect(listParams()[0]).toMatchObject(expected))
    expect(nav.replace).not.toHaveBeenCalled()
  })

  it.each([
    ['Hall', 'Hall'],
    ['', null],
  ])('moves the selected items to "%s"', async (typed, sent) => {
    vi.mocked(api.post).mockResolvedValue({ updated: 1, failed: 0, errors: [], has_more: false })
    render(<WardrobePage />, { wrapper })

    await screen.findAllByText('Oxford')
    fireEvent.click(screen.getByText(messages.common.selectAll))
    fireEvent.click(screen.getByRole('button', { name: labels.action }))
    fireEvent.change(await screen.findByLabelText(labels.label), { target: { value: typed } })
    fireEvent.click(screen.getByRole('button', { name: 'Save' }))

    await waitFor(() =>
      expect(api.post).toHaveBeenCalledWith('/items/bulk/location', {
        item_ids: ['i1'],
        storage_location: sent,
      }),
    )
    await waitFor(() => expect(screen.queryByLabelText(labels.label)).not.toBeInTheDocument())
  })
})
