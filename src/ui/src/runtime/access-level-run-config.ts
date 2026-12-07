/**
 * How the access level travels with a run: in the custom field of
 * assistant-ui's RunConfig, which the composer holds and the runtime passes,
 * as it was when the question was sent, to the chat model adapter.
 */
import type { RunConfig } from '@assistant-ui/react'
import { ACCESS_LEVELS, DEFAULT_ACCESS_LEVEL, type AccessLevel } from '@/query/query-contract'

const ACCESS_LEVEL_KEY = 'accessLevel'

/** The run configuration that carries the access level. */
export function runConfigWithAccessLevel(accessLevel: AccessLevel): RunConfig {
  return { custom: { [ACCESS_LEVEL_KEY]: accessLevel } }
}

/** The access level a run configuration carries; the default when it carries none or another value. */
export function accessLevelOfRunConfig(runConfig: RunConfig): AccessLevel {
  const value = runConfig.custom?.[ACCESS_LEVEL_KEY]
  return ACCESS_LEVELS.find((accessLevel) => accessLevel === value) ?? DEFAULT_ACCESS_LEVEL
}
