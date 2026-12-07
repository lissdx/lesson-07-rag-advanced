import { AccessLevelSelect } from '@/components/access-level-select'
import { Thread, type ThreadComponents } from '@/components/assistant-ui/elements/thread.aui'
import { StageLog } from '@/components/stage-log'
import { QueryRuntimeProvider } from '@/runtime/query-runtime-provider'

const THREAD_COMPONENTS: ThreadComponents = { ComposerExtra: AccessLevelSelect }

function App() {
  return (
    <QueryRuntimeProvider>
      <main className="flex h-svh flex-col">
        <h1 className="border-border text-foreground border-b px-4 py-3 text-lg font-semibold">NovaOps RAG</h1>
        <div className="min-h-0 flex-1">
          <Thread components={THREAD_COMPONENTS} />
        </div>
        <StageLog />
      </main>
    </QueryRuntimeProvider>
  )
}

export default App
