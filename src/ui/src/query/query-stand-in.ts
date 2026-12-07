/**
 * The stand-in: answers a query in the browser with one fixed sample cited
 * answer after a fixed wait, with no backend, no network and no model. Only
 * runtime/query-runtime-provider.tsx imports it. From UI stage 5, the
 * server's HTTP/SSE answer takes its place.
 */
import type { QueryAnswer, QueryRequest } from './query-contract'

/** How long the stand-in waits before it answers, so the running indicator shows. */
export const STAND_IN_WAIT_MS = 1500

const SAMPLE_SOURCES = ['handbook/severance.md', 'handbook/making-a-career.md'] as const

const SAMPLE_BODY = [
  'A real answer states each fact with the document it came from, as this sample does.',
  '',
  '**Severance** follows a formula [handbook/severance.md]:',
  '',
  '- 4 weeks of base pay [handbook/severance.md];',
  '- 2 more weeks for each completed year of service [handbook/severance.md];',
  '- at most 16 weeks in total [handbook/severance.md].',
  '',
  'How a promotion is decided is described in the career guide [handbook/making-a-career.md].',
].join('\n')

export async function answerQuery(request: QueryRequest): Promise<QueryAnswer> {
  await new Promise<void>((resolve) => setTimeout(resolve, STAND_IN_WAIT_MS))
  return { text: `${demonstrationLine(request)}\n\n${SAMPLE_BODY}`, sources: SAMPLE_SOURCES }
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
