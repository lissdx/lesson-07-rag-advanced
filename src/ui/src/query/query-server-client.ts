/**
 * The server client: sends one question to POST /api/query and passes the run's events on
 * as they arrive, without checking their content or order. start, note and stage become
 * the run's reports; answer becomes the end report, then the answer it returns. It is the
 * one module of the page that knows the server's events (server/query/schemas.py). A
 * failure (an error status, an error event, a lost connection, a stream closed without
 * the answer) reports the run's failure when its start was passed on, then throws a short
 * message for the chat. Only runtime/query-runtime-provider.tsx imports this module.
 */
import { createParser } from 'eventsource-parser'
import type { AccessLevel, QueryAnswer, QueryRequest, QueryRunReportListener } from './query-contract'

const QUERY_URL = '/api/query'
const LOST_CONNECTION = 'The connection to the server was lost.'
const CLOSED_WITHOUT_ANSWER = 'The server closed the stream before the answer.'

/** The events of server/query/schemas.py, by their field type. */
type QueryServerEvent =
  | { readonly type: 'start'; readonly question: string; readonly access_level: AccessLevel }
  | { readonly type: 'note'; readonly text: string }
  | { readonly type: 'stage'; readonly name: string; readonly duration_ms: number }
  | { readonly type: 'answer'; readonly text: string; readonly sources: readonly string[] }
  | { readonly type: 'error'; readonly message: string }

/** What the stream has ended with so far: the answer, or the server's error message. */
type QueryStreamOutcome = { answer: QueryAnswer | null; serverError: string | null }

export async function answerQuery(
  request: QueryRequest,
  runReportListener: QueryRunReportListener,
): Promise<QueryAnswer> {
  let started = false
  const fail = (message: string): never => {
    if (started) runReportListener({ kind: 'failure' })
    throw new Error(message)
  }

  let response: Response
  try {
    response = await fetch(QUERY_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
      body: JSON.stringify({ question: request.question, access_level: request.accessLevel }),
    })
  } catch {
    return fail(LOST_CONNECTION)
  }
  if (!response.ok || response.body === null) return fail(await errorStatusMessage(response))

  const outcome: QueryStreamOutcome = { answer: null, serverError: null }
  const parser = createParser({
    onEvent(message) {
      const event = parsedEvent(message.data)
      if (event === null) return
      switch (event.type) {
        case 'start':
          started = true
          runReportListener({ kind: 'start', accessLevel: event.access_level, question: event.question })
          break
        case 'note':
          runReportListener({ kind: 'note', text: event.text })
          break
        case 'stage':
          runReportListener({ kind: 'step', step: { name: event.name, durationMs: event.duration_ms } })
          break
        case 'answer':
          runReportListener({ kind: 'end' })
          outcome.answer = { text: event.text, sources: event.sources }
          break
        case 'error':
          outcome.serverError = event.message
          break
      }
    },
  })

  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  try {
    while (outcome.answer === null && outcome.serverError === null) {
      const { done, value } = await reader.read()
      if (done) break
      parser.feed(decoder.decode(value, { stream: true }))
    }
  } catch {
    return fail(LOST_CONNECTION)
  } finally {
    void reader.cancel().catch(() => {})
  }
  if (outcome.answer !== null) return outcome.answer
  return fail(outcome.serverError ?? CLOSED_WITHOUT_ANSWER)
}

/** The event of an SSE message's data, or null when the data is not JSON. */
function parsedEvent(data: string): QueryServerEvent | null {
  try {
    return JSON.parse(data) as QueryServerEvent
  } catch {
    return null
  }
}

/** The refusal's detail when the body holds one, or the status. */
async function errorStatusMessage(response: Response): Promise<string> {
  try {
    const body: unknown = await response.json()
    if (typeof body === 'object' && body !== null && 'detail' in body && typeof body.detail === 'string') {
      return body.detail
    }
  } catch {
    // Not JSON, such as the 502 of Vite's proxy when the server is down.
  }
  return `The server could not answer (HTTP ${response.status}).`
}
