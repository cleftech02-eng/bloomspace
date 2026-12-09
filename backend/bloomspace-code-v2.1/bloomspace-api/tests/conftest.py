import json, os, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import psycopg, pytest

# A tiny fake Brevo: it records every email request our code sends.
SENT = []
class FakeBrevo(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        SENT.append({"api_key": self.headers.get("api-key"), **body})
        self.send_response(201); self.end_headers(); self.wfile.write(b"{}")
    def log_message(self, *a): pass

_server = HTTPServer(("127.0.0.1", 0), FakeBrevo)
threading.Thread(target=_server.serve_forever, daemon=True).start()

DB = "postgresql://postgres:dev@localhost:5432/bloomspace"
os.environ.update(DATABASE_URL=DB, JWT_SECRET="test-secret-test-secret-test-secret-123",
                  BREVO_API_KEY="test-key", MAIL_FROM="no-reply@test.dev",
                  BREVO_URL=f"http://127.0.0.1:{_server.server_port}/v3/smtp/email")

from fastapi.testclient import TestClient
from app.main import app

@pytest.fixture()
def client():
    SENT.clear()
    with psycopg.connect(DB, autocommit=True) as c:
        c.execute("truncate users, verification_codes, cycles, reliability_events cascade")
        c.execute("update invite_codes set uses = 0")
    return TestClient(app)

@pytest.fixture()
def db():
    with psycopg.connect(DB, autocommit=True, row_factory=psycopg.rows.dict_row) as c:
        yield c

def last_code():
    import re
    return re.search(r"<b>(\d{6})</b>", SENT[-1]["htmlContent"]).group(1)
