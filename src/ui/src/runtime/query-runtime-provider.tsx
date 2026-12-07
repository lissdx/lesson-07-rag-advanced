/**
 * The runtime of the chat: assistant-ui's LocalRuntime, which owns the
 * messages. Its chat model adapter passes the newest question and the access
 * level of its run configuration (RunConfig.custom.accessLevel, set by the
 * access-level selector) to the stand-in, and returns the answer as one
 * message: the text, then one document source per cited file.
 * From UI stage 5, the server's HTTP/SSE answer takes the stand-in's place;
 * the chat's components do not change.
 */
import type { ReactNode } from 'react'
import {
  AssistantRuntimeProvider,
  useLocalRuntime,
  type ChatModelAdapter,
  type ThreadAssistantMessagePart,
  type ThreadMessage,
} from '@assistant-ui/react'
import type { QueryAnswer } from '@/query/query-contract'
import { answerQuery } from '@/query/query-stand-in'
import { accessLevelOfRunConfig } from './access-level-run-config'

const queryChatModelAdapter: ChatModelAdapter = {
  async run({ messages, runConfig }) {
    const answer = await answerQuery({
      question: newestQuestion(messages),
      accessLevel: accessLevelOfRunConfig(runConfig),
    })
    return { content: answerParts(answer) }
  },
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
  const runtime = useLocalRuntime(queryChatModelAdapter)
  return <AssistantRuntimeProvider runtime={runtime}>{children}</AssistantRuntimeProvider>
}
