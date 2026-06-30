import { branch, flow, step } from '@flowmark/protocol'

type ReplayOptions = {
  artifactRows: string[]
}

function parseArtifacts(rows: string[]): string[] {
  return rows.map((row) => row.trim()).filter(Boolean)
}

function buildReplayInputs(artifacts: string[]): string[] {
  return artifacts.map((artifact) => `input:${artifact}`)
}

export const loadReplayInputs = flow(
  'load replay inputs',
  function loadReplayInputs(opts: ReplayOptions): string[] {
    const artifacts = step(
      'parses saved artifacts',
      parseArtifacts,
      { level: 'support', tags: ['artifacts'] }
    )(opts.artifactRows)

    if (branch('has no replay artifacts', artifacts.length === 0, { level: 'core' })) {
      return []
    }

    return step('builds replay inputs', buildReplayInputs, { level: 'core' })(artifacts)
  },
  { level: 'core', tags: ['replay'] }
)
