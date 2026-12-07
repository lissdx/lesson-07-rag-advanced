/**
 * The contract of one query, as the query pipeline takes and answers it:
 * the access levels, the request and the answer. The server answers it from
 * UI stage 5, through query/query-server-client.ts.
 * A run reports its start, a note, its steps and its end to a listener,
 * then returns the answer; a run that fails after its start reports a failure.
 */

/** The access levels: the keys of [access] in settings.toml, which the server checks from UI stage 5. */
export const ACCESS_LEVELS = ['employee', 'manager'] as const

export type AccessLevel = (typeof ACCESS_LEVELS)[number]

/** Selected when the page opens: the lesser access. */
export const DEFAULT_ACCESS_LEVEL: AccessLevel = 'employee'

export type QueryRequest = {
  readonly question: string
  readonly accessLevel: AccessLevel
}

export type QueryAnswer = {
  /** The answer in Markdown; each fact is followed by the name of its source in square brackets. */
  readonly text: string
  /** Each cited source name once, in the order of its first citation, as Citations.sources of the pipeline. */
  readonly sources: readonly string[]
}

/** One step of a run, reported when it ends. */
export type QueryStep = {
  /** The name of the pipeline's processor, as its handler gives it to yapypl. */
  readonly name: string
  /** How long the step took, in milliseconds. */
  readonly durationMs: number
}

/** What a run reports before its answer, in this order: its start, a note, its steps, its end. */
export type QueryRunReport =
  | { readonly kind: 'start'; readonly accessLevel: AccessLevel; readonly question: string }
  | { readonly kind: 'note'; readonly text: string }
  | { readonly kind: 'step'; readonly step: QueryStep }
  | { readonly kind: 'end' }
  /** The run failed after its start; it reports no end and returns no answer. */
  | { readonly kind: 'failure' }

/** Receives each report of a run, in the order of the run. */
export type QueryRunReportListener = (report: QueryRunReport) => void
