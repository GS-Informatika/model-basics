import contextlib
import io
import json
import unittest
from unittest.mock import patch

import demo


class DemoTests(unittest.TestCase):
    def test_tool_result_goes_back_into_chat_history(self):
        requests = []
        call = {"function": {"name": demo.TOOL["name"], "arguments": {"id": "playtest"}}}
        assistant = {"role": "assistant", "content": "", "tool_calls": [call]}

        def fake_chat(payload):
            requests.append(list(payload["messages"]))
            if len(requests) == 1:
                self.assertEqual(payload["tools"][0]["function"], demo.TOOL)
                return assistant
            return {"role": "assistant", "content": "At 14:20 in room B-12."}

        with contextlib.redirect_stdout(io.StringIO()):
            demo.tools_demo(fake_chat)
        first, second = requests
        self.assertEqual([message["role"] for message in first], ["user"])
        self.assertEqual(second[1], assistant)
        self.assertEqual(second[2]["role"], "tool")
        self.assertEqual(second[2]["tool_name"], demo.TOOL["name"])
        self.assertEqual(json.loads(second[2]["content"]), demo.SCHEDULE["playtest"])

    def test_tool_rejects_bad_names_and_arguments(self):
        for name, args in (
            ("other_tool", {"id": "playtest"}),
            (demo.TOOL["name"], {"id": "../../secret"}),
            (demo.TOOL["name"], {"id": ["playtest"]}),
        ):
            with self.subTest(name=name, args=args):
                result = demo.run_tool({"function": {"name": name, "arguments": args}})
                self.assertIn("error", json.loads(result["content"]))

    def test_benchmark_reads_stream_and_uses_server_timings(self):
        streamed = io.BytesIO(
            b'{"message":{"content":""},"done":false}\n'
            b'{"message":{"content":"A"},"done":false}\n'
            b'{"done":true,"prompt_eval_count":20,"prompt_eval_duration":500000000,'
            b'"eval_count":10,"eval_duration":2000000000}\n'
        )
        with patch.object(demo, "request", side_effect=[io.BytesIO(), io.BytesIO(), streamed]) as request:
            with patch.object(demo.time, "perf_counter", side_effect=[30, 30.25]):
                result = demo.benchmark_sample(demo.Q4, [])
        self.assertEqual(result, (0.25, 40, 5, 10))
        self.assertEqual(request.call_args_list[0].args[1]["keep_alive"], 0)
        self.assertTrue(request.call_args_list[2].args[1]["stream"])


if __name__ == "__main__":
    unittest.main()
