import json
import sqlite3
import unittest
from unittest.mock import patch

import httpx2
import openai
import pandas as pd
from streamlit.testing.v1 import AppTest

from utils import MODELS, read_result


class AppTests(unittest.TestCase):
    def test_read_only(self):
        df = pd.DataFrame({"x": [1, 2]})
        for sql in ["DROP TABLE csv", "ATTACH ':memory:' AS other", "PRAGMA database_list"]:
            with self.assertRaises(sqlite3.Error):
                read_result(df, sql)
        self.assertEqual(read_result(df, "SELECT count(*) FROM csv")["data"], [(2,)])

    def test_switch_to_gemini(self):
        def respond(request):
            self.assertEqual(request.url.host, "generativelanguage.googleapis.com")
            self.assertEqual(request.url.path, "/v1beta/openai/chat/completions")
            self.assertEqual(request.headers["authorization"], "Bearer google-test")
            body = json.loads(request.content)
            self.assertEqual(body["model"], MODELS["Gemini"])
            payload = json.loads(body["messages"][-1]["content"])
            if "response_format" in body:
                self.assertEqual(body["response_format"]["type"], "json_schema")
                content = json.dumps({"kind": payload["question"], "sql": "SELECT x, y FROM csv"})
            else:
                self.assertEqual(payload["result"]["data"], [[1, 5]])
                content = "Five"
            return httpx2.Response(200, json={"choices": [
                {"index": 0, "finish_reason": "stop",
                 "message": {"role": "assistant", "content": content}},
            ]})

        def client(**kwargs):
            return openai.OpenAI(**kwargs, http_client=httpx2.Client(
                transport=httpx2.MockTransport(respond)))

        app = AppTest.from_file("main.py", default_timeout=15).run()
        app.file_uploader[0].upload("data.csv", b"x,y\n1,5\n", "text/csv")
        app.text_input[0].set_value("openai-test").run()
        app.selectbox[0].select("Gemini").run()
        self.assertEqual(app.text_input[0].value, "")
        app.text_input[0].set_value("google-test")
        with patch("utils.OpenAI", client):
            for kind in ("answer", "table", "bar", "line", "scatter"):
                app.text_area[0].set_value(kind)
                app.button[0].click().run()
                self.assertFalse(app.exception or app.error or app.info)
                if kind == "answer":
                    self.assertEqual(app.markdown[0].value, "Five")
                elif kind == "table":
                    self.assertEqual(len(app.dataframe), 2)
                else:
                    self.assertTrue(app.get("vega_lite_chart"))
        app.selectbox[0].select("OpenAI").run()
        self.assertEqual(app.text_input[0].value, "openai-test")
        app.selectbox[0].select("Gemini").run()
        self.assertEqual(app.text_input[0].value, "google-test")

    def test_ui(self):
        def respond(request):
            body = json.loads(request.content)
            self.assertFalse(body["store"])
            if kind == "404":
                return httpx2.Response(404, json={"error": {"message": "private detail"}})
            if "format" in body.get("text", {}):
                text = json.dumps({"kind": kind, "sql": "SELECT x, sum(y) AS total FROM csv GROUP BY x"})
            else:
                self.assertEqual(json.loads(body["input"])["result"]["data"], [[1, 5], [2, 7]])
                text = "Total 12"
            return httpx2.Response(200, json={
                "id": "resp_test", "object": "response", "status": "completed",
                "output": [{"type": "message", "role": "assistant", "id": "msg_test",
                            "status": "completed", "content": [
                                {"type": "output_text", "text": text, "annotations": []}]}],
            })

        def client(api_key):
            return openai.OpenAI(api_key=api_key, http_client=httpx2.Client(
                transport=httpx2.MockTransport(respond)))

        app = AppTest.from_file("main.py", default_timeout=15).run()
        app.file_uploader[0].upload("test.csv", b"x,y\n1,2\n1,3\n2,7\n", "text/csv")
        app.text_input[0].set_value("test")
        with patch("utils.OpenAI", client):
            for kind in ("answer", "table", "bar", "line", "scatter", "404"):
                with self.subTest(kind=kind):
                    app.text_area[0].set_value(kind)
                    app.button[0].click().run()
                    self.assertFalse(app.exception)
                    if kind == "404":
                        self.assertIn("404", app.error[0].value)
                        self.assertNotIn("private detail", app.error[0].value)
                        continue
                    self.assertFalse(app.error)
                    if kind == "answer":
                        self.assertEqual(app.markdown[0].value, "Total 12")
                    elif kind == "table":
                        self.assertEqual(app.dataframe[-1].value["total"].tolist(), [5, 7])
                    else:
                        spec = json.loads(app.get("vega_lite_chart")[0].proto.spec)
                        marks = [layer["mark"]["type"] for layer in spec.get("layer", [spec])]
                        self.assertIn("circle" if kind == "scatter" else kind, marks)


if __name__ == "__main__":
    unittest.main()
