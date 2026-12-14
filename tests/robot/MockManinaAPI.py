"""A local HTTP server that answers /v1/locate and /v1/act like the Manina API, for the smoke suite."""
import json
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

FOUND = {"id": "loc_0", "on_screen": True, "point": {"x": 270, "y": 600}, "box": [200, 550, 340, 650],
         "present_prob": 0.97, "confidence": 0.9}
ABSENT = {"id": "loc_1", "on_screen": False, "point": {"x": 5, "y": 5}, "present_prob": 0.04, "confidence": 0.1}
ACT = [{"id": "act_0", "op": "TAP", "step": "step 1", "point": {"x": 270, "y": 600}, "planned": "1. Tap Wi-Fi"},
       {"id": "act_1", "op": "DONE", "step": "done", "answer": "Wi-Fi is on"}]


class MockManinaAPI(object):
    ROBOT_LIBRARY_SCOPE = "GLOBAL"

    def __init__(self):
        self.requests = []
        self.act_turn = 0

    def start_mock_api(self):
        lib = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                lib.requests.append((self.path, self.headers.get("Authorization"), body))
                if self.headers.get("Authorization") != "Bearer hsk_test_smoke":
                    return self._send(401, {"error": "invalid_key"})
                if self.path == "/v1/locate":
                    return self._send(200, ABSENT if "missing" in body["text"] else FOUND)
                step = ACT[min(lib.act_turn, len(ACT) - 1)]
                lib.act_turn += 1
                return self._send(200, step)

            def _send(self, status, out):
                data = json.dumps(out).encode()
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *args):
                pass

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        os.environ["MANINA_LLM"] = "http://127.0.0.1:{}".format(self.server.server_port)
        os.environ["MANINA_API_KEY"] = "hsk_test_smoke"

    def stop_mock_api(self):
        self.server.shutdown()

    def api_calls_should_be(self, count):
        if len(self.requests) != int(count):
            raise AssertionError("{} API calls, expected {}".format(len(self.requests), count))
