# player_save_flow.gd flow

```mermaid
flowchart TD
  flow_1["start Android game session\nstart_android_session"]
  flow_1_item_1["loads player save\nload_player_save"]
  flow_1_item_2{"has no saved game"}
  flow_1_item_3["restores player state\nrestore_player_state"]
  flow_1_terminal_2(["returns"])
  flow_1 --> flow_1_item_1
  flow_1_item_1 --> flow_1_item_2
  flow_1_item_2 -->|yes| flow_1_terminal_2
  flow_1_item_2 -->|no| flow_1_item_3
```
