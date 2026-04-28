interface Props {
  page: number
  pages: number
  total: number
  onPage: (p: number) => void
}

export function Pagination({ page, pages, total, onPage }: Props) {
  if (pages <= 1) return null

  const pageNumbers: (number | '…')[] = []
  for (let i = 1; i <= pages; i++) {
    if (i === 1 || i === pages || Math.abs(i - page) <= 1) {
      pageNumbers.push(i)
    } else if (pageNumbers[pageNumbers.length - 1] !== '…') {
      pageNumbers.push('…')
    }
  }

  return (
    <div className="flex items-center justify-between mt-10">
      <p className="text-sm text-gray-500">
        Page <span className="font-medium">{page}</span> of{' '}
        <span className="font-medium">{pages}</span> &mdash; {total} total
      </p>

      <div className="flex items-center gap-1">
        <PageBtn label="←" disabled={page === 1} onClick={() => onPage(page - 1)} />
        {pageNumbers.map((n, i) =>
          n === '…' ? (
            <span key={`ellipsis-${i}`} className="px-2 text-gray-400 text-sm select-none">…</span>
          ) : (
            <PageBtn key={n} label={String(n)} active={n === page} onClick={() => onPage(n as number)} />
          )
        )}
        <PageBtn label="→" disabled={page === pages} onClick={() => onPage(page + 1)} />
      </div>
    </div>
  )
}

function PageBtn({
  label, active, disabled, onClick,
}: {
  label: string; active?: boolean; disabled?: boolean; onClick: () => void
}) {
  return (
    <button
      onClick={onClick}
      disabled={disabled}
      className={`
        min-w-[2rem] h-8 px-2 rounded text-sm font-medium transition
        ${active
          ? 'bg-blue-600 text-white shadow-sm'
          : 'text-gray-600 hover:bg-gray-100 disabled:opacity-30 disabled:cursor-not-allowed'}
      `}
    >
      {label}
    </button>
  )
}
