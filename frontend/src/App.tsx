import { useEffect, useRef, useState } from 'react'
import { fetchJournals, searchJournals } from './api/journals'
import { JournalCard } from './components/JournalCard'
import { JournalDetail } from './components/JournalDetail'
import { Pagination } from './components/Pagination'
import { SearchBar } from './components/SearchBar'
import type { Journal } from './types/journal'

export default function App() {
  const [journals, setJournals] = useState<Journal[]>([])
  const [selected, setSelected] = useState<Journal | null>(null)
  const [query, setQuery] = useState('')
  const [page, setPage] = useState(1)
  const [pages, setPages] = useState(1)
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [isSearching, setIsSearching] = useState(false)

  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null)

  // Debounced search vs paginated browse
  useEffect(() => {
    if (debounceRef.current) clearTimeout(debounceRef.current)

    debounceRef.current = setTimeout(() => {
      if (query.trim()) {
        setIsSearching(true)
        runSearch(query.trim())
      } else {
        setIsSearching(false)
        setPage(1)
        loadPage(1)
      }
    }, 350)

    return () => { if (debounceRef.current) clearTimeout(debounceRef.current) }
  }, [query])

  // Re-fetch when page changes (browse mode only)
  useEffect(() => {
    if (!isSearching) loadPage(page)
  }, [page]) // eslint-disable-line react-hooks/exhaustive-deps

  async function loadPage(p: number) {
    setLoading(true)
    setError(null)
    try {
      const res = await fetchJournals(p)
      setJournals(res.data)
      setPages(res.pages)
      setTotal(res.total)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load journals')
    } finally {
      setLoading(false)
    }
  }

  async function runSearch(q: string) {
    setLoading(true)
    setError(null)
    try {
      const res = await searchJournals(q)
      setJournals(res.data)
      setTotal(res.total)
      setPages(1)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Search failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-50">

      {/* ── Header ───────────────────────────────────────────────────────── */}
      <header className="bg-white border-b border-gray-200 sticky top-0 z-30">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between gap-6 flex-wrap">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-blue-600 flex items-center justify-center shrink-0">
              <svg className="w-4 h-4 text-white" fill="none" stroke="currentColor" strokeWidth={2.5} viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round"
                  d="M12 6.042A8.967 8.967 0 0 0 6 3.75c-1.052 0-2.062.18-3 .512v14.25A8.987 8.987 0 0 1 6 18c2.305 0 4.408.867 6 2.292m0-14.25a8.966 8.966 0 0 1 6-2.292c1.052 0 2.062.18 3 .512v14.25A8.987 8.987 0 0 0 18 18a8.967 8.967 0 0 0-6 2.292m0-14.25v14.25" />
              </svg>
            </div>
            <div>
              <h1 className="text-base font-bold text-gray-900 leading-none">Journal Extraction</h1>
              {!loading && !error && (
                <p className="text-xs text-gray-400 mt-0.5">
                  {total} document{total !== 1 ? 's' : ''} extracted
                </p>
              )}
            </div>
          </div>

          <SearchBar
            value={query}
            onChange={setQuery}
            total={total}
            isSearching={isSearching}
          />
        </div>
      </header>

      {/* ── Main ─────────────────────────────────────────────────────────── */}
      <main className="max-w-7xl mx-auto px-6 py-10">

        {/* Loading skeleton */}
        {loading && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {Array.from({ length: 6 }).map((_, i) => (
              <div key={i} className="bg-white rounded-xl border border-gray-200 p-6 animate-pulse space-y-3">
                <div className="h-3 w-16 bg-gray-200 rounded-full" />
                <div className="h-5 w-4/5 bg-gray-200 rounded" />
                <div className="h-3 w-3/5 bg-gray-200 rounded" />
                <div className="space-y-2 pt-1">
                  <div className="h-3 w-full bg-gray-100 rounded" />
                  <div className="h-3 w-full bg-gray-100 rounded" />
                  <div className="h-3 w-2/3 bg-gray-100 rounded" />
                </div>
              </div>
            ))}
          </div>
        )}

        {/* Error */}
        {!loading && error && (
          <div className="flex flex-col items-center justify-center py-24 gap-3 text-center">
            <div className="w-12 h-12 rounded-full bg-red-50 flex items-center justify-center">
              <svg className="w-6 h-6 text-red-400" fill="none" stroke="currentColor" strokeWidth={1.5} viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round"
                  d="M12 9v3.75m-9.303 3.376c-.866 1.5.217 3.374 1.948 3.374h14.71c1.73 0 2.813-1.874 1.948-3.374L13.949 3.378c-.866-1.5-3.032-1.5-3.898 0L2.697 16.126ZM12 15.75h.007v.008H12v-.008Z" />
              </svg>
            </div>
            <p className="text-sm font-medium text-gray-700">Could not reach the API</p>
            <p className="text-xs text-gray-400 max-w-xs">{error}</p>
            <button
              onClick={() => loadPage(page)}
              className="mt-2 text-xs font-medium text-blue-600 hover:text-blue-700 underline underline-offset-2"
            >
              Try again
            </button>
          </div>
        )}

        {/* Empty state */}
        {!loading && !error && journals.length === 0 && (
          <div className="flex flex-col items-center justify-center py-24 gap-3 text-center">
            <div className="w-12 h-12 rounded-full bg-gray-100 flex items-center justify-center">
              <svg className="w-6 h-6 text-gray-400" fill="none" stroke="currentColor" strokeWidth={1.5} viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round"
                  d="M19.5 14.25v-2.625a3.375 3.375 0 0 0-3.375-3.375h-1.5A1.125 1.125 0 0 1 13.5 7.125v-1.5a3.375 3.375 0 0 0-3.375-3.375H8.25m0 12.75h7.5m-7.5 3H12M10.5 2.25H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 0 0-9-9Z" />
              </svg>
            </div>
            {isSearching ? (
              <>
                <p className="text-sm font-medium text-gray-700">No results for &ldquo;{query}&rdquo;</p>
                <p className="text-xs text-gray-400">Try a different search term</p>
              </>
            ) : (
              <>
                <p className="text-sm font-medium text-gray-700">No journals extracted yet</p>
                <p className="text-xs text-gray-400 max-w-xs">
                  Drop a PDF or TXT into <code className="bg-gray-100 px-1 rounded">data/</code> and the
                  pipeline will process it automatically.
                </p>
              </>
            )}
          </div>
        )}

        {/* Journal grid */}
        {!loading && !error && journals.length > 0 && (
          <>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {journals.map(j => (
                <JournalCard key={j.id} journal={j} onClick={() => setSelected(j)} />
              ))}
            </div>

            {!isSearching && (
              <Pagination page={page} pages={pages} total={total} onPage={setPage} />
            )}
          </>
        )}
      </main>

      {/* ── Detail panel ─────────────────────────────────────────────────── */}
      <JournalDetail journal={selected} onClose={() => setSelected(null)} />
    </div>
  )
}
