import type { Journal, PaginatedResponse, SearchResponse } from '../types/journal'

const BASE = (import.meta.env.VITE_API_URL as string | undefined) ?? 'http://localhost:8000'

async function request<T>(path: string): Promise<T> {
  const res = await fetch(`${BASE}${path}`)
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`)
  return res.json() as Promise<T>
}

export const fetchJournals = (page = 1, limit = 12): Promise<PaginatedResponse> =>
  request(`/journals?page=${page}&limit=${limit}`)

export const fetchJournal = (id: string): Promise<Journal> =>
  request(`/journals/${id}`)

export const searchJournals = (q: string, limit = 50): Promise<SearchResponse> =>
  request(`/journals/search?q=${encodeURIComponent(q)}&limit=${limit}`)
