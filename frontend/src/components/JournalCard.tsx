import type { Journal } from '../types/journal'

interface Props {
  journal: Journal
  onClick: () => void
}

export function JournalCard({ journal, onClick }: Props) {
  const title = journal.title ?? journal.file_name

  return (
    <article
      onClick={onClick}
      className="group bg-white rounded-xl border border-gray-200 p-6 flex flex-col gap-3
                 hover:border-blue-300 hover:shadow-md transition-all cursor-pointer"
    >
      {/* Top meta */}
      <div className="flex items-center gap-2 flex-wrap">
        {journal.publication_year && (
          <span className="text-xs font-semibold text-blue-700 bg-blue-50 px-2.5 py-0.5 rounded-full">
            {journal.publication_year}
          </span>
        )}
        {journal.journal_name && (
          <span className="text-xs text-gray-400 truncate">{journal.journal_name}</span>
        )}
      </div>

      {/* Title */}
      <h3 className="font-semibold text-gray-900 text-[15px] leading-snug group-hover:text-blue-700 transition-colors line-clamp-2">
        {title}
      </h3>

      {/* Authors */}
      {journal.authors.length > 0 && (
        <p className="text-sm text-gray-500 truncate">
          {journal.authors.join(', ')}
        </p>
      )}

      {/* Abstract preview */}
      {journal.abstract && (
        <p className="text-sm text-gray-600 leading-relaxed line-clamp-3 flex-1">
          {journal.abstract}
        </p>
      )}

      {/* Footer */}
      <div className="flex items-center justify-between pt-1 mt-auto">
        {journal.doi ? (
          <span className="text-xs text-gray-400 font-mono truncate max-w-[60%]">
            {journal.doi}
          </span>
        ) : <span />}
        <span className="text-xs font-medium text-blue-600 group-hover:translate-x-0.5 transition-transform">
          View details →
        </span>
      </div>
    </article>
  )
}
