import unittest

from flowmark.extractors.gdscript import extract_flows as extract_gdscript_flows
from flowmark.extractors.python import extract_flows as extract_python_flows
from flowmark.extractors.typescript import extract_flows as extract_typescript_flows
from flowmark.renderers import render_mermaid


PYTHON_SOURCE = """
from flowmark import branch, flow, loop, step


@flow("publish blog post", level="core", tags=["content"])
def publish_blog_post(post_id: str) -> str:
    post = step("loads draft post", load_draft_post, level="support", tags=["persistence"])(post_id)
    if branch("post is publishable", post.ready, level="core"):
        return step("publishes post", publish_post, level="core")(post)
    return "draft"
"""

PYTHON_LOOP_SOURCE = """
from flowmark import flow, loop, step


@flow("notify subscribers")
def notify_subscribers(post_id: str) -> None:
    subscribers = step("loads subscribers", load_subscribers)(post_id)
    for subscriber in loop("each subscriber", subscribers):
        step("sends notification", send_notification)(subscriber)
"""


TYPESCRIPT_SOURCE = """
import { branch, flow, step } from '@flowmark/protocol'

export const loadReplayInputs = flow(
  'load replay inputs',
  function loadReplayInputs(opts: Options) {
    const artifacts = step(
      'parses saved artifacts',
      parseArtifacts,
      { level: 'support', tags: ['artifacts'] }
    )(opts.rows)
    if (branch('has no replay artifacts', artifacts.length === 0, { level: 'core' })) {
      return []
    }
    return step('builds replay inputs', buildReplayInputs)(artifacts)
  },
  { level: 'core', tags: ['replay'] }
)
"""


TYPESCRIPT_LOOP_SOURCE = """
import { flow, loop, step } from '@flowmark/protocol'

export const notifySubscribers = flow(
  'notify subscribers',
  function notifySubscribers(postId: string) {
    const subscribers = step('loads subscribers', loadSubscribers)(postId)
    for (const subscriber of loop('each subscriber', subscribers)) {
      step('sends notification', sendNotification)(subscriber)
    }
  }
)
"""


GDSCRIPT_SOURCE = """
extends Node

func start_android_session(slot_id: String) -> Dictionary:
\tFlowmark.flow("start Android game session", {"level": "core", "tags": ["gameplay"]})
\tvar save_callable = load_player_save.bind(slot_id)
\tvar save = Flowmark.step("loads player save", "load_player_save", save_callable, {"level": "support", "tags": ["persistence"]}).call()
\tif Flowmark.branch("has no saved game", save.is_empty(), {"level": "core"}):
\t\treturn {}
\treturn Flowmark.step("restores player state", "restore_player_state", restore_player_state.bind(save)).call()
"""


class ExtractorTest(unittest.TestCase):
    def test_extracts_python_flow(self) -> None:
        flows = extract_python_flows(PYTHON_SOURCE)

        self.assertEqual(len(flows), 1)
        self.assertEqual(flows[0].language, "python")
        self.assertEqual(flows[0].label, "publish blog post")
        self.assertEqual(flows[0].level, "core")
        self.assertEqual(flows[0].tags, ["content"])
        self.assertEqual(flows[0].steps[0].level, "support")
        self.assertEqual(flows[0].steps[0].tags, ["persistence"])
        self.assertEqual(
            [(item.kind, item.label, item.target) for item in flows[0].items],
            [
                ("step", "loads draft post", "load_draft_post"),
                ("branch", "post is publishable", None),
                ("step", "publishes post", "publish_post"),
            ],
        )

    def test_extracts_typescript_flow_with_terminal_branch(self) -> None:
        flows = extract_typescript_flows(TYPESCRIPT_SOURCE)
        graph = render_mermaid(flows)

        self.assertEqual(flows[0].language, "typescript")
        self.assertEqual(flows[0].tags, ["replay"])
        self.assertEqual(flows[0].steps[0].level, "support")
        self.assertEqual(flows[0].steps[0].tags, ["artifacts"])
        self.assertEqual(flows[0].branches[0].level, "core")
        self.assertEqual(flows[0].branches[0].yes_terminal, "returns")
        self.assertIn('flow_1_item_2{"has no replay artifacts"}', graph)
        self.assertIn("flow_1_item_2 -->|yes| flow_1_terminal_2", graph)
        self.assertIn("flow_1_item_2 -->|no| flow_1_item_3", graph)

    def test_extracts_gdscript_flow_with_terminal_branch(self) -> None:
        flows = extract_gdscript_flows(GDSCRIPT_SOURCE)
        graph = render_mermaid(flows)

        self.assertEqual(flows[0].language, "gdscript")
        self.assertEqual(flows[0].label, "start Android game session")
        self.assertEqual(flows[0].tags, ["gameplay"])
        self.assertEqual(flows[0].steps[0].tags, ["persistence"])
        self.assertEqual(
            [(step.label, step.target) for step in flows[0].steps],
            [
                ("loads player save", "load_player_save"),
                ("restores player state", "restore_player_state"),
            ],
        )
        self.assertIn("flow_1_item_2 -->|yes| flow_1_terminal_2", graph)

    def test_extracts_python_loop(self) -> None:
        flows = extract_python_flows(PYTHON_LOOP_SOURCE)
        graph = render_mermaid(flows)

        self.assertEqual(
            [(item.kind, item.label, item.target) for item in flows[0].items],
            [
                ("step", "loads subscribers", "load_subscribers"),
                ("loop", "each subscriber", "subscribers"),
                ("step", "sends notification", "send_notification"),
            ],
        )
        self.assertIn("flow_1_item_2 -->|each| flow_1_item_3", graph)
        self.assertIn("flow_1_item_3 -->|next| flow_1_item_2", graph)

    def test_extracts_typescript_loop(self) -> None:
        flows = extract_typescript_flows(TYPESCRIPT_LOOP_SOURCE)
        graph = render_mermaid(flows)

        self.assertEqual(flows[0].loops[0].label, "each subscriber")
        self.assertEqual(flows[0].loops[0].target, "subscribers")
        self.assertIn("flow_1_item_2 -->|each| flow_1_item_3", graph)


if __name__ == "__main__":
    unittest.main()
