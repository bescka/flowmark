# blog.py flow

```mermaid
flowchart TD
  flow_1["publish blog post\npublish_blog_post"]
  flow_1_item_1["loads draft post\nload_draft_post"]
  flow_1_item_2["checks post is publishable\ncheck_post_is_publishable"]
  flow_1_item_3["publishes post\npublish_post"]
  flow_1_item_4["notifies author\nnotify_author"]
  flow_1 --> flow_1_item_1
  flow_1_item_1 --> flow_1_item_2
  flow_1_item_2 --> flow_1_item_3
  flow_1_item_3 --> flow_1_item_4
```
