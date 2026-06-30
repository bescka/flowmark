# replay.ts flow

```mermaid
flowchart TD
  flow_1["load replay inputs\nloadReplayInputs"]
  flow_1_item_1["parses saved artifacts\nparseArtifacts"]
  flow_1_item_2{"has no replay artifacts"}
  flow_1_item_3["builds replay inputs\nbuildReplayInputs"]
  flow_1_terminal_2(["returns"])
  flow_1 --> flow_1_item_1
  flow_1_item_1 --> flow_1_item_2
  flow_1_item_2 -->|yes| flow_1_terminal_2
  flow_1_item_2 -->|no| flow_1_item_3
```
