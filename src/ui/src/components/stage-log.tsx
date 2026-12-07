import { useEffect, useId, useRef } from 'react'
import { CircleCheck } from 'lucide-react'
import { ScrollArea } from '@/components/ui/scroll-area'
import { useStageLog, type StageLogRun } from '@/runtime/stage-log-state'

/** The stage log: every run of the page, with its start line, note, rows and end line, below the chat. */
export function StageLog() {
  const { runs } = useStageLog()
  const headingId = useId()
  const logEndRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    logEndRef.current?.scrollIntoView({ block: 'nearest' })
  }, [runs])

  return (
    <section
      aria-labelledby={headingId}
      className="border-border bg-background flex h-1/3 min-h-32 shrink-0 flex-col border-t"
    >
      <h2 id={headingId} className="text-foreground px-4 pt-2 text-sm font-semibold">
        Stage log
      </h2>
      <ScrollArea className="min-h-0 flex-1">
        <ol aria-label="Runs" className="divide-border flex flex-col divide-y px-4 text-sm">
          {runs.map((run) => (
            <StageLogRunItem key={run.number} run={run} />
          ))}
        </ol>
        <div ref={logEndRef} />
      </ScrollArea>
    </section>
  )
}

function StageLogRunItem({ run }: { readonly run: StageLogRun }) {
  return (
    <li className="flex flex-col gap-1 py-2">
      <p className="text-foreground font-medium wrap-break-word">
        Run {run.number} · {run.accessLevel} · {run.question}
      </p>
      {run.note === null ? null : <p className="text-muted-foreground text-xs">{run.note}</p>}
      <ol aria-label={`Steps of run ${run.number}`} className="flex flex-col gap-1 ps-3">
        {run.steps.map((step, index) => (
          <li key={index} className="flex items-center gap-2">
            <CircleCheck aria-hidden="true" className="text-primary size-4 shrink-0" />
            <span className="sr-only">completed:</span>
            <span className="text-foreground font-mono">{step.name}</span>
            <span className="text-muted-foreground ms-auto tabular-nums">{durationText(step.durationMs)}</span>
          </li>
        ))}
      </ol>
      {run.end === 'ended' ? <p className="text-muted-foreground">Run {run.number} ended</p> : null}
      {run.end === 'failed' ? <p className="text-destructive">Run {run.number} failed</p> : null}
    </li>
  )
}

/** A duration in seconds with one decimal: 400 → "0.4 s". */
function durationText(durationMs: number): string {
  return `${(durationMs / 1000).toFixed(1)} s`
}
