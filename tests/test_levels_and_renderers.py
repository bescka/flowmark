import json
import unittest

from flowmark.config import config_for_mode
from flowmark.levels import filter_flows_by_level
from flowmark.model import GraphFlow, GraphItem, SourceSpan
from flowmark.renderers import render_mermaid, render_outline_json, render_outline_markdown, render_test_plan_markdown


class LevelAndRendererTest(unittest.TestCase):
    def test_filters_lower_levels_while_preserving_higher_levels(self) -> None:
        flow = GraphFlow(
            label="start session",
            target="start_session",
            language="python",
            items=[
                GraphItem(kind="step", label="loads save", target="load_save", level="core"),
                GraphItem(kind="step", label="formats label", target="format_label", level="utility"),
            ],
        )

        filtered = filter_flows_by_level([flow], "core")

        self.assertEqual([item.label for item in filtered[0].items], ["loads save"])

    def test_renders_filtered_mermaid_graph(self) -> None:
        flow = GraphFlow(
            label="start session",
            target="start_session",
            language="python",
            items=[
                GraphItem(kind="step", label="loads save", target="load_save", level="support"),
                GraphItem(kind="step", label="formats label", target="format_label", level="utility"),
            ],
        )

        graph = render_mermaid([flow], level="support")

        self.assertIn("loads save", graph)
        self.assertNotIn("formats label", graph)

    def test_renders_outline_json_and_markdown(self) -> None:
        flow = GraphFlow(
            label="start session",
            target="start_session",
            language="python",
            tags=["gameplay"],
            items=[GraphItem(kind="step", label="loads save", target="load_save")],
        )

        outline = json.loads(render_outline_json([flow]))
        markdown = render_outline_markdown([flow])

        self.assertEqual(outline["flows"][0]["label"], "start session")
        self.assertEqual(outline["flows"][0]["children"][0]["target"], "load_save")
        self.assertIn("## start session", markdown)

    def test_renders_test_plan_from_branches(self) -> None:
        flow = GraphFlow(
            label="start session",
            target="start_session",
            language="python",
            items=[
                GraphItem(kind="step", label="loads save", target="load_save"),
                GraphItem(kind="branch", label="has no save", yes_terminal="returns"),
                GraphItem(kind="step", label="restores state", target="restore_state"),
            ],
        )

        plan = render_test_plan_markdown([flow])

        self.assertIn("## start session", plan)
        self.assertIn("- has no save", plan)
        self.assertIn("yes: returns", plan)

    def test_renders_test_plan_from_loops(self) -> None:
        flow = GraphFlow(
            label="notify subscribers",
            target="notify_subscribers",
            language="python",
            items=[
                GraphItem(kind="step", label="loads subscribers", target="load_subscribers"),
                GraphItem(
                    kind="loop",
                    label="each subscriber",
                    target="subscribers",
                    body_span=SourceSpan(start=100, end=200),
                ),
                GraphItem(
                    kind="step",
                    label="sends notification",
                    target="send_notification",
                    span=SourceSpan(start=120, end=150),
                ),
            ],
        )

        plan = render_test_plan_markdown([flow])

        self.assertIn("### Loop Cases", plan)
        self.assertIn("- each subscriber", plan)
        self.assertIn("each: sends notification", plan)

    def test_config_modes_are_opt_in(self) -> None:
        relaxed = config_for_mode("relaxed")
        strict = config_for_mode("strict-hierarchy")

        self.assertFalse(relaxed.hierarchy.require_item_level)
        self.assertTrue(strict.hierarchy.require_item_level)


if __name__ == "__main__":
    unittest.main()
