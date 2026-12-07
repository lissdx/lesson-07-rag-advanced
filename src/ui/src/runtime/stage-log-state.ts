/**
 * The state of the stage log: the runs of the page, held apart from the
 * chat's messages, at most STAGE_LOG_MAX_LINES lines, the oldest runs dropped
 * whole past that. QueryRuntimeProvider owns it with useReducer, whose
 * dispatch is the listener of each run: a start opens the next run, numbered
 * by the count of starts since the page opened; a note, a step, an end or a
 * failure goes to the last run, and an end or a failure closes it. The stage
 * log reads it with useStageLog(). The reports come from the server client,
 * from the server's stream.
 */
import { createContext, use } from 'react'
import type { AccessLevel, QueryRunReport, QueryStep } from '@/query/query-contract'

/** The most lines the stage log keeps: start lines, notes, rows and end lines. */
export const STAGE_LOG_MAX_LINES = 500

export type StageLogRun = {
  /** The count of the starts since the page opened, this run's included. */
  readonly number: number
  readonly accessLevel: AccessLevel
  readonly question: string
  /** The run's note, or null when the run gave none. */
  readonly note: string | null
  /** The steps of the run, in the order they were reported. */
  readonly steps: readonly QueryStep[]
  /** How the run closed, or null while it lasts. */
  readonly end: StageLogRunEnd | null
}

/** A run that ended with its answer, or failed after its start. */
export type StageLogRunEnd = 'ended' | 'failed'

export type StageLog = {
  /** The starts since the page opened, the dropped runs' included. */
  readonly startCount: number
  /** The runs kept, in the order they started. */
  readonly runs: readonly StageLogRun[]
}

export const EMPTY_STAGE_LOG: StageLog = { startCount: 0, runs: [] }

export function stageLogReducer(stageLog: StageLog, report: QueryRunReport): StageLog {
  return withinLineCap(withReport(stageLog, report))
}

function withReport(stageLog: StageLog, report: QueryRunReport): StageLog {
  if (report.kind === 'start') {
    const run: StageLogRun = {
      number: stageLog.startCount + 1,
      accessLevel: report.accessLevel,
      question: report.question,
      note: null,
      steps: [],
      end: null,
    }
    return { startCount: run.number, runs: [...stageLog.runs, run] }
  }
  const lastRun = stageLog.runs.at(-1)
  if (lastRun === undefined) return stageLog // a report before any start belongs to no run
  return { ...stageLog, runs: [...stageLog.runs.slice(0, -1), runWithReport(lastRun, report)] }
}

/** The log with its oldest runs dropped whole until it holds at most STAGE_LOG_MAX_LINES lines; the last run stays. */
function withinLineCap(stageLog: StageLog): StageLog {
  let lineCount = stageLog.runs.reduce((count, run) => count + runLineCount(run), 0)
  let droppedRunCount = 0
  for (const run of stageLog.runs.slice(0, -1)) {
    if (lineCount <= STAGE_LOG_MAX_LINES) break
    lineCount -= runLineCount(run)
    droppedRunCount += 1
  }
  return droppedRunCount === 0 ? stageLog : { ...stageLog, runs: stageLog.runs.slice(droppedRunCount) }
}

/** The lines of a run: its start line, its note when it has one, its rows, its end or failure line when it has closed. */
function runLineCount(run: StageLogRun): number {
  return 1 + (run.note === null ? 0 : 1) + run.steps.length + (run.end === null ? 0 : 1)
}

function runWithReport(run: StageLogRun, report: Exclude<QueryRunReport, { kind: 'start' }>): StageLogRun {
  switch (report.kind) {
    case 'note':
      return { ...run, note: report.text }
    case 'step':
      return { ...run, steps: [...run.steps, report.step] }
    case 'end':
      return { ...run, end: 'ended' }
    case 'failure':
      return { ...run, end: 'failed' }
  }
}

export const StageLogContext = createContext<StageLog>(EMPTY_STAGE_LOG)

/** The runs of the page, for the stage log. */
export function useStageLog(): StageLog {
  return use(StageLogContext)
}
