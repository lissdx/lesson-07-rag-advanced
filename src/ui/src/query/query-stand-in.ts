/**
 * The stand-in: plays the sample run of a query in the browser, with no
 * backend, no network and no model. It reports the run's start with the
 * access level and the question it received, the run's note, then each step
 * after a wait as long as the step's sample duration, then the run's end, and
 * returns the sample cited answer. SAMPLE_RUN is the one record of the sample
 * run; UI stage 5 reproduces it. Only runtime/query-runtime-provider.tsx
 * imports this module. From UI stage 5, the server's HTTP/SSE stream takes
 * its place.
 */
import type { QueryAnswer, QueryRequest, QueryRunReportListener, QueryStep } from './query-contract'

/** The sample run: its note, its steps with their durations, and the answer's fixed body and sources. */
const SAMPLE_RUN = {
  note: 'Demonstration run: the steps and their durations are a sample; no pipeline ran.',
  steps: [
    { name: 'query-embedding', durationMs: 400 },
    { name: 'subject-planning', durationMs: 300 },
    { name: 'retrieval', durationMs: 500 },
    { name: 'reranking', durationMs: 900 },
    { name: 'answering', durationMs: 1400 },
    { name: 'citation', durationMs: 300 },
  ],
  answerBody: [
    'A real answer states each fact with the document it came from, as this sample does.',
    '',
    '**Severance** follows a formula [handbook/severance.md]:',
    '',
    '- 4 weeks of base pay [handbook/severance.md];',
    '- 2 more weeks for each completed year of service [handbook/severance.md];',
    '- at most 16 weeks in total [handbook/severance.md].',
    '',
    'How a promotion is decided is described in the career guide [handbook/making-a-career.md].',
  ].join('\n'),
  answerSources: ['handbook/severance.md', 'handbook/making-a-career.md'],
} as const satisfies {
  readonly note: string
  readonly steps: readonly QueryStep[]
  readonly answerBody: string
  readonly answerSources: readonly string[]
}

export async function answerQuery(
  request: QueryRequest,
  runReportListener: QueryRunReportListener,
): Promise<QueryAnswer> {
  runReportListener({ kind: 'start', accessLevel: request.accessLevel, question: request.question })
  runReportListener({ kind: 'note', text: SAMPLE_RUN.note })
  for (const step of SAMPLE_RUN.steps) {
    await waitFor(step.durationMs)
    runReportListener({ kind: 'step', step })
  }
  runReportListener({ kind: 'end' })
  return { text: `${demonstrationLine(request)}\n\n${SAMPLE_RUN.answerBody}`, sources: SAMPLE_RUN.answerSources }
}

function waitFor(durationMs: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, durationMs))
}

function demonstrationLine({ question, accessLevel }: QueryRequest): string {
  return (
    '**Demonstration answer:** the stand-in in the browser wrote it; no RAG pipeline ran. ' +
    `Access level: \`${accessLevel}\`. Question: ${literalMarkdown(question)}`
  )
}

/** The text with its line breaks as spaces and every ASCII punctuation mark escaped, so Markdown shows it as typed. */
function literalMarkdown(text: string): string {
  return text.trim().split(/\s+/).join(' ').replace(/[!-/:-@[-`{-~]/g, '\\$&')
}
