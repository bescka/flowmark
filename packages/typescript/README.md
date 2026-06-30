# @flowmark/protocol

TypeScript marker helpers for Flowmark.

```ts
import { branch, flow, step } from '@flowmark/protocol'

export const loadReplayInputs = flow(
  'load replay inputs',
  async function loadReplayInputs(opts: Options) {
    const rows = await step(
      'loads saved rows',
      loadRows,
      { level: 'support', tags: ['persistence'] }
    )(opts.id)

    if (branch('has no saved rows', rows.length === 0, { level: 'core' })) {
      return []
    }

    return step('maps rows to inputs', mapRowsToInputs)(rows)
  },
  { level: 'core', tags: ['replay'] }
)
```

The helpers are runtime pass-throughs. Static tools read the markers and generate Flowmark graphs.

Metadata is optional in normal Flowmark usage. Add `level` or `tags` when they help graph filtering, outlines, or stricter project checks.
