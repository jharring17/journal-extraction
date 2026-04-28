export interface JournalSection {
  heading: string
  summary: string
}

export interface Journal {
  id: string
  file_name: string
  file_path: string
  title: string | null
  authors: string[]
  abstract: string | null
  keywords: string[]
  doi: string | null
  journal_name: string | null
  publication_year: string | null
  main_findings: string | null
  methodology: string | null
  sections: JournalSection[]
  extracted_at: string | null
}

export interface PaginatedResponse {
  data: Journal[]
  total: number
  page: number
  limit: number
  pages: number
}

export interface SearchResponse {
  data: Journal[]
  query: string
  total: number
}
