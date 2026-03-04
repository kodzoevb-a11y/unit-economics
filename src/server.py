from __future__ import annotations

import json
import os
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict

from calculate_unit_economics import calculate_unit_economics, load_dictionaries


ROOT = Path(__file__).resolve().parent
STATIC_DIR = ROOT / "static"


class UnitEconomicsHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STATIC_DIR), **kwargs)

    def _send_json(self, payload: Dict[str, Any], status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path == "/health":
            self._send_json({"ok": True})
            return

        if self.path == "/dictionaries/summary":
            dictionaries = load_dictionaries()
            self._send_json(
                {
                    "volumeRanges": len(dictionaries["volumeRanges"]),
                    "fboTariffs": len(dictionaries["logisticsTariffTables"]["fbo"]),
                    "fbsTariffs": len(dictionaries["logisticsTariffTables"]["fbs"]),
                    "markupsByCluster": len(dictionaries["markupsByCluster"]),
                    "taxSystemMapping": len(dictionaries["taxSystemMapping"]),
                    "commissionsRows": len(dictionaries["commissionsMapping"]["byCategoryAndType"]),
                }
            )
            return

        return super().do_GET()

    def do_POST(self) -> None:
        if self.path != "/calculate":
            self._send_json({"error": "Not found"}, status=HTTPStatus.NOT_FOUND)
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length)
            payload = json.loads(body.decode("utf-8"))
        except Exception as exc:
            self._send_json({"error": f"Invalid JSON payload: {exc}"}, status=HTTPStatus.BAD_REQUEST)
            return

        try:
            result = calculate_unit_economics(payload)
        except Exception as exc:
            self._send_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)
            return

        self._send_json(result)


def run(host: str = "127.0.0.1", port: int = 8000) -> None:
    bind_host = os.getenv("HOST", host)
    bind_port = int(os.getenv("PORT", str(port)))

    server = ThreadingHTTPServer((bind_host, bind_port), UnitEconomicsHandler)
    print(f"Server started: http://{bind_host}:{bind_port}")
    server.serve_forever()


if __name__ == "__main__":
    run()
