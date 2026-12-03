"""Run the local diagnosis API with Python's standard library."""

import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import sqlite3
from urllib.parse import urlsplit

from diagnosis import get_round


class DiagnosisHandler(BaseHTTPRequestHandler):
    def send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if urlsplit(self.path).path != "/api/diagnosis/round":
            self.send_json(404, {"error": "Ruta desconocida."})
            return
        if self.headers.get_content_type() != "application/json":
            self.send_json(415, {"error": "Se requiere application/json."})
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            size = 0
        if not 0 < size <= 32_768:
            # A request body that is not consumed cannot share this connection.
            self.close_connection = True
            self.send_json(413 if size > 32_768 else 400, {"error": "Tamaño de solicitud inválido."})
            return
        try:
            payload = json.loads(self.rfile.read(size))
            if not isinstance(payload, dict):
                raise ValueError("Se esperaba un objeto con las respuestas.")
            result = get_round(payload.get("answers"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            self.send_json(400, {"error": "JSON inválido."})
        except ValueError as error:
            self.send_json(400, {"error": str(error)})
        except (sqlite3.Error, RuntimeError) as error:
            self.log_error("%s", error)
            self.send_json(500, {"error": "No se pudo consultar el catálogo de diagnóstico."})
        else:
            self.send_json(200, result)

    def setup(self):
        super().setup()
        self.connection.settimeout(10)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    address = ("127.0.0.1", args.port)
    with ThreadingHTTPServer(address, DiagnosisHandler) as server:
        print(f"API local en http://{address[0]}:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
