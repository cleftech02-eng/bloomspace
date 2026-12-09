import app.routers.auth as auth_router
from tests.conftest import SENT, last_code

SIGNUP = {"full_name": "Ada Obi", "email": "Ada@Example.com", "password": "longpassword1",
          "track": "programme_coordinator", "invite_code": "dilp123"}

def signup(client, **over):
    return client.post("/auth/signup", json={**SIGNUP, **over})

def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}

def test_wrong_invite_code_gives_400(client):
    assert signup(client, invite_code="nope").status_code == 400

def test_signup_emails_a_code_and_sets_no_cookie(client):
    r = signup(client)
    assert r.status_code == 201 and "token" not in r.cookies
    assert SENT[-1]["to"] == [{"email": "ada@example.com"}] and SENT[-1]["api_key"] == "test-key"
    assert len(last_code()) == 6

def test_duplicate_email_gives_409_and_keeps_the_invite_seat(client, db):
    signup(client)
    assert signup(client).status_code == 409
    assert db.execute("select uses from invite_codes").fetchone()["uses"] == 1

def test_unverified_user_cannot_use_the_app(client):
    signup(client)
    assert client.get("/me").status_code == 401
    assert client.post("/auth/login", json={"email": "ada@example.com", "password": "longpassword1"}).status_code == 403

def test_wrong_code_400_right_code_signs_in(client):
    signup(client)
    assert client.post("/auth/verify-code", json={"email": "ada@example.com", "code": "000000"}).status_code == 400
    r = client.post("/auth/verify-code", json={"email": "ada@example.com", "code": last_code()})
    assert r.status_code == 200 and "token" in r.cookies
    me = client.get("/me").json()
    assert me["reliability"] == 100 and me["reliability_stars"] == 5.0

def test_code_is_blocked_after_five_wrong_attempts(client):
    signup(client)
    for _ in range(5):
        client.post("/auth/verify-code", json={"email": "ada@example.com", "code": "000000"})
    assert client.post("/auth/verify-code", json={"email": "ada@example.com", "code": last_code()}).status_code == 400

def test_login_wrong_password_401_then_ok(client):
    signup(client)
    client.post("/auth/verify-code", json={"email": "ada@example.com", "code": last_code()})
    client.post("/auth/logout")
    assert client.post("/auth/login", json={"email": "ada@example.com", "password": "wrongpassword"}).status_code == 401
    assert client.post("/auth/login", json={"email": "ada@example.com", "password": "longpassword1"}).status_code == 200

def verified(client):
    signup(client)
    client.post("/auth/verify-code", json={"email": "ada@example.com", "code": last_code()})

def test_preparation_days_everything_locked(client):
    verified(client)
    d = client.get("/tasks").json()
    assert d["current_week"] == 0 and all(t["locked"] for t in d["tasks"])
    assert len(d["tasks"]) == 5 and d["tasks"][0]["title"] == "Understand the programme"

def test_week_one_opens_on_the_first_monday(client, db):
    verified(client)
    db.execute("update cycles set start_monday = now() - interval '1 hour'")
    d = client.get("/tasks").json()
    assert d["current_week"] == 1
    assert [t["locked"] for t in d["tasks"]] == [False, True, True, True, True]
    assert d["tasks"][0]["deliverables"][1]["type"] == "tool"

def test_tools_match_the_track(client):
    verified(client)
    names = [t["name"] for t in client.get("/tools").json()]
    assert any("Trello" in n for n in names) and not any("Figma" in n for n in names)

def test_reliability_event_shows_in_me(client, db):
    verified(client)
    uid = db.execute("select id from users").fetchone()["id"]
    db.execute("insert into reliability_events(user_id, delta, reason) values (%s, -10, 'missed week')", (uid,))
    assert client.get("/me").json()["reliability"] == 90

FAKE = {"email": "grace@example.com", "email_verified": True, "name": "Grace Eze", "sub": "g-123"}

def test_google_signup_still_needs_the_emailed_code(client, monkeypatch):
    monkeypatch.setattr(auth_router, "verify_google_token", lambda t: FAKE)
    r = client.post("/auth/google", json={"id_token": "x", "track": "product_design", "invite_code": "DILP123"})
    assert r.status_code == 200 and "token" not in r.cookies
    assert client.get("/me").status_code == 401
    ok = client.post("/auth/verify-code", json={"email": "grace@example.com", "code": last_code()})
    assert ok.status_code == 200 and client.get("/me").json()["track"] == "product_design"

def test_google_first_time_needs_invite_and_track(client, monkeypatch):
    monkeypatch.setattr(auth_router, "verify_google_token", lambda t: FAKE)
    assert client.post("/auth/google", json={"id_token": "x"}).status_code == 400
    assert client.post("/auth/google", json={"id_token": "x", "track": "product_design", "invite_code": "bad"}).status_code == 400

def test_google_returning_user_needs_no_invite(client, monkeypatch):
    monkeypatch.setattr(auth_router, "verify_google_token", lambda t: FAKE)
    body = {"id_token": "x", "track": "product_design", "invite_code": "DILP123"}
    client.post("/auth/google", json=body)
    n = len(SENT)
    assert client.post("/auth/google", json={"id_token": "x"}).status_code == 200 and len(SENT) == n + 1

def test_bad_google_token_gives_401(client, monkeypatch):
    import app.google_auth as ga
    def boom(*a, **k): raise ValueError("bad token")
    monkeypatch.setattr(ga.id_token, "verify_oauth2_token", boom)
    assert client.post("/auth/google", json={"id_token": "garbage"}).status_code == 401

def test_google_unreachable_gives_503(client, monkeypatch):
    import app.google_auth as ga
    from google.auth.exceptions import TransportError
    def boom(*a, **k): raise TransportError("offline")
    monkeypatch.setattr(ga.id_token, "verify_oauth2_token", boom)
    assert client.post("/auth/google", json={"id_token": "x"}).status_code == 503

def test_google_unverified_email_gives_401(client, monkeypatch):
    import app.google_auth as ga
    monkeypatch.setattr(ga.id_token, "verify_oauth2_token", lambda *a, **k: {**FAKE, "email_verified": False})
    assert client.post("/auth/google", json={"id_token": "x"}).status_code == 401
