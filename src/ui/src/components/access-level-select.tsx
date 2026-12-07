/** The access level of the next question, in the composer's action row: the Thread's ComposerExtra slot. */
import { useAui, useAuiState } from '@assistant-ui/react'
import { Label } from '@/components/ui/label'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { ACCESS_LEVELS } from '@/query/query-contract'
import { accessLevelOfRunConfig, runConfigWithAccessLevel } from '@/runtime/access-level-run-config'

export function AccessLevelSelect() {
  const aui = useAui()
  const accessLevel = useAuiState((state) => accessLevelOfRunConfig(state.composer.runConfig))
  const selectAccessLevel = (value: string) => {
    const chosen = ACCESS_LEVELS.find((candidate) => candidate === value)
    if (chosen) aui.composer.setRunConfig(runConfigWithAccessLevel(chosen))
  }
  return (
    <div className="flex items-center gap-2">
      <Label htmlFor="access-level" className="text-muted-foreground text-sm">
        Access level
      </Label>
      <Select value={accessLevel} onValueChange={selectAccessLevel}>
        <SelectTrigger id="access-level" size="sm">
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          {ACCESS_LEVELS.map((level) => (
            <SelectItem key={level} value={level}>
              {level}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  )
}
