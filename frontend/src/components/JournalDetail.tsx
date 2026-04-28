import { useEffect } from 'react'
import type { Journal } from '../types/journal'

interface Props {
  journal: Journal | null
  onClose: () => void
}

export function JournalDetail({ journal, onClose }: Props) {
  // Close on Escape
  useEffect(() => {
    const handler = (e: KeyboardEvent) => { if (e.key === 'Escape') onClose() }
    document.addEventListener('keydown', handler)
    return () => document.removeEventListener('keydown', handler)
  }, [onClose])

  if (!journal) return null

  const title = journal.title ?? journal.file_name

  return (
    <>
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-black/40 z-40 animate-[fadeIn_150ms_ease]"
        onClick={onClose}
      />

      {/* Slide-over panel */}
      <aside className="fixed right-0 top-0 h-full w-full max-w-2xl bg-white z-50 shadow-2xl
                        flex flex-col overflow-hidden animate-[slideIn_200ms_ease]">

        {/* Sticky header */}
        <div className="shrink-0 border-b border-gray-100 px-8 py-5">
          <div className="flex items-start justify-between gap-4">
            <div className="min-w-0">
              <h2 className="text-xl font-bold text-gray-900 leading-snug">{title}</h2>
              {journal.authors.length > 0 && (
                <p className="text-sm text-gray-500 mt-1 truncate">
                  {journal.authors.join(', ')}
                </p>
              )}
            </div>
            <button
              onClick={onClose}
              className="shrink-0 mt-0.5 text-gray-400 hover:text-gray-700 hover:bg-gray-100
                         rounded-lg w-8 h-8 flex items-center justify-center transition"
              aria-label="Close"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" strokeWidth={2} viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>

          {/* Metadata pills */}
          <div className="flex flex-wrap gap-2 mt-4">
            {journal.publication_year && <Pill icon="📅" text={journal.publication_year} />}
            {journal.journal_name && <Pill icon="🏛" text={journal.journal_name} />}
            {journal.doi && <Pill icon="🔗" text={journal.doi} mono />}
          </div>
        </div>

        {/* Scrollable body */}
        <div className="flex-1 overflow-y-auto px-8 py-6 space-y-7">

          {journal.abstract && (
            <Section title="Abstract" text={journal.abstract} />
          )}

          {journal.main_findings && (
            <Section title="Main Findings" text={journal.main_findings} />
          )}

          {journal.methodology && (
            <Section title="Methodology" text={journal.methodology} />
          )}

          {journal.sections.length > 0 && (
            <div>
              <SectionTitle>Sections</SectionTitle>
              <div className="space-y-3 mt-3">
                {journal.sections.map((s, i) => (
                  <div key={i} className="border-l-2 border-blue-200 pl-4">
                    <p className="text-sm font-semibold text-gray-800">{s.heading}</p>
                    <p className="text-sm text-gray-600 mt-0.5 leading-relaxed">{s.summary}</p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {journal.keywords.length > 0 && (
            <div>
              <SectionTitle>Keywords</SectionTitle>
              <div className="flex flex-wrap gap-2 mt-3">
                {journal.keywords.map((k, i) => (
                  <span key={i}
                    className="text-xs bg-gray-100 text-gray-700 px-3 py-1 rounded-full border border-gray-200">
                    {k}
                  </span>
                ))}
              </div>
            </div>
          )}

        </div>
      </aside>

      <style>{`
        @keyframes fadeIn  { from { opacity: 0 } to { opacity: 1 } }
        @keyframes slideIn { from { transform: translateX(100%) } to { transform: translateX(0) } }
      `}</style>
    </>
  )
}

function Pill({ icon, text, mono }: { icon: string; text: string; mono?: boolean }) {
  return (
    <span className="inline-flex items-center gap-1.5 text-xs bg-gray-100 text-gray-600
                     border border-gray-200 px-2.5 py-1 rounded-full max-w-xs truncate">
      <span>{icon}</span>
      <span className={mono ? 'font-mono' : ''}>{text}</span>
    </span>
  )
}

function SectionTitle({ children }: { children: React.ReactNode }) {
  return (
    <h3 className="text-xs font-bold text-gray-400 uppercase tracking-widest">
      {children}
    </h3>
  )
}

function Section({ title, text }: { title: string; text: string }) {
  return (
    <div>
      <SectionTitle>{title}</SectionTitle>
      <p className="mt-2 text-sm text-gray-700 leading-relaxed">{text}</p>
    </div>
  )
}
