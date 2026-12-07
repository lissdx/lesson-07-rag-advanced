/**
 * The contract of one query, as the query pipeline takes and answers it:
 * the access levels, the request and the answer. The stand-in answers it in
 * UI stage 3; the server answers it from UI stage 5.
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
