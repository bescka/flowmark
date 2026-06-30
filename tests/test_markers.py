import unittest

from flowmark import branch, flow, loop, step, trace_flow


def load_value(value: str) -> str:
    return value


def uppercase(value: str) -> str:
    return value.upper()


@flow("process value")
def process_value(value: str) -> str:
    loaded = step("loads value", load_value)(value)
    if branch("has value", bool(loaded)):
        return step("uppercases value", uppercase)(loaded)
    return ""


@flow("process values")
def process_values(values: list[str]) -> list[str]:
    results: list[str] = []
    for value in loop("each value", values):
        if branch("has value", bool(value)):
            results.append(step("uppercases value", uppercase)(value))
    return results


class MarkerTest(unittest.TestCase):
    def test_traces_steps_and_branches(self) -> None:
        result, trace = trace_flow(process_value, "hello")

        self.assertEqual(result, "HELLO")
        self.assertEqual(trace.label, "process value")
        self.assertEqual(
            [(step_trace.label, step_trace.target) for step_trace in trace.steps],
            [("loads value", "load_value"), ("uppercases value", "uppercase")],
        )
        self.assertEqual(
            [(branch_trace.label, branch_trace.result) for branch_trace in trace.branches],
            [("has value", True)],
        )

    def test_traces_loops(self) -> None:
        _result, trace = trace_flow(process_values, ["a", ""])

        self.assertEqual(
            [(loop_trace.label, loop_trace.target) for loop_trace in trace.loops],
            [("each value", "['a', '']")],
        )


if __name__ == "__main__":
    unittest.main()
