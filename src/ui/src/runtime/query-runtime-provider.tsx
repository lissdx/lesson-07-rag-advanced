/**
 * The runtime of the chat: assistant-ui's LocalRuntime, which owns the
 * messages, and the state of the stage log, which holds the runs of the page
 * apart from them. Its chat model adapter passes the newest question and the
 * access level of its run configuration (RunConfig.custom.accessLevel, set
 * by the access-level selector) to the server client, with the stage log's
 * dispatch as the listener of the run's reports, so the server's events reach
 * the stage log; it returns the answer as one message: the text, then one
 * document source per cited file. A failure reaches the chat as the error of
 * the message. In UI stage 6 the query pipeline takes the sample run's place
 * behind QueryExecution, and the events and the page do not change.
 */
import { useMemo, useReducer, type ReactNode } from 'react'
import {
  AssistantRuntimeProvider,
  useLocalRuntime,
  type ChatModelAdapter,
  type ThreadAssistantMessagePart,
  type ThreadMessage,
} from '@assistant-ui/react'
import type { QueryAnswer, QueryRunReportListener } from '@/query/query-contract'
import { answerQuery } from '@/query/query-server-client'
import { accessLevelOfRunConfig } from './access-level-run-config'
import { EMPTY_STAGE_LOG, StageLogContext, stageLogReducer } from './stage-log-state'

function createQueryChatModelAdapter(runReportListener: QueryRunReportListener): ChatModelAdapter {
  return {
    async run({ messages, runConfig }) {
      const answer = await answerQuery(
        { question: newestQuestion(messages), accessLevel: accessLevelOfRunConfig(runConfig) },
        runReportListener,
      )
      return { content: answerParts(answer) }
    },
  }
}

/** The text of the newest user message: each question is a request of its own. */
function newestQuestion(messages: readonly ThreadMessage[]): string {
  const message = messages.findLast((candidate) => candidate.role === 'user')
  return (message?.content ?? []).map((part) => (part.type === 'text' ? part.text : '')).join('')
}

/** The answer text, then one document source part per source, in the answer's order. */
function answerParts(answer: QueryAnswer): ThreadAssistantMessagePart[] {
  return [
    { type: 'text', text: answer.text },
    ...answer.sources.map((name) => ({
      type: 'source' as const,
      sourceType: 'document' as const,
      id: name,
      title: name,
      mediaType: 'text/markdown',
    })),
  ]
}

export function QueryRuntimeProvider({ children }: { readonly children: ReactNode }) {
  const [stageLog, stageLogDispatch] = useReducer(stageLogReducer, EMPTY_STAGE_LOG)
  const chatModelAdapter = useMemo(() => createQueryChatModelAdapter(stageLogDispatch), [stageLogDispatch])
  const runtime = useLocalRuntime(chatModelAdapter)
  return (
    <AssistantRuntimeProvider runtime={runtime}>
      <StageLogContext value={stageLog}>{children}</StageLogContext>
    </AssistantRuntimeProvider>
  )
}
