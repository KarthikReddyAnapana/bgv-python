import os
# Imports tempfile for use in this module.
import tempfile

# Set the test database before importing the app, which creates its engine at import time.
# Tests share this temporary database, leaving backend/data untouched.
# Stores os.path.join(tempfile.gettempdir(), 'bgv_test.sqlite') in _db.
_db = os.path.join(tempfile.gettempdir(), "bgv_test.sqlite")
# Checks the condition os.path.exists(_db).
if os.path.exists(_db):
    # Executes os.remove(_db).
    os.remove(_db)
# Stores f'sqlite:///{_db}' in os.environ['DATABASE_URL'].
os.environ["DATABASE_URL"] = f"sqlite:///{_db}"
# Stores 'development' in os.environ['APP_ENV'].
os.environ["APP_ENV"] = "development"

import pytest
# Imports TestClient from fastapi.testclient.
from fastapi.testclient import TestClient
from sqlmodel import Session, select

# Imports engine from app.database.
from app.database import engine
# Imports app from app.main.
from app.main import app
# Imports Organization, User, UserRole from app.models.
from app.models import Organization, User, UserRole
# Imports hash_password from app.security.
from app.security import hash_password

# Stores {'psNumber': '12345', 'requestedByName': 'Jane PM', 'rrNumber': 10, 'employeeType': 'YET_TO_JOIN', 'candidateId': 'CAND- in VALID_PAYLOAD.
VALID_PAYLOAD = {
    "psNumber": "12345",
    "requestedByName": "Jane PM",
    "rrNumber": 10,
    "employeeType": "YET_TO_JOIN",
    "candidateId": "CAND-1",
    "resourceName": "John Doe",
    "resourceType": "EXTERNAL",
    "geoRegion": "APAC",
    "country": "INDIA",
    "status": "PENDING",
    "bgvInitiatedBy": "Jane PM",
    "onboardingType": "REGULAR_REQUEST",
    "requestSubmittedOn": "2024-01-01",
    "userRole": "PM",
}


@pytest.fixture(scope="module")
# Defines the client function; arguments: none.
def client():
    # Uses the managed context for TestClient(app).
    with TestClient(app) as c:
        # Evaluates (yield c).
        yield c


# Defines the token function; arguments: client.
def _token(client) -> str:
    # Stores client.post('/api/auth/login', json={'email': 'admin@demo.com', 'password': 'Password123!'}) in res.
    res = client.post("/api/auth/login", json={"email": "admin@demo.com", "password": "Password123!"})
    # Asserts that res.status_code == 200 is true.
    assert res.status_code == 200
    # Returns res.json()['data']['token'] to the caller.
    return res.json()["data"]["token"]


# Defines the token for function; arguments: client, email, password.
def _token_for(client, email: str, password: str = "Password123!") -> str:
    # Stores client.post('/api/auth/login', json={'email': email, 'password': password}) in res.
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200
    return res.json()["data"]["token"]


# Defines the test login success function; arguments: client.
def test_login_success(client):
    # Stores client.post('/api/auth/login', json={'email': 'hr@demo.com', 'password': 'Password123!'}) in res.
    res = client.post("/api/auth/login", json={"email": "hr@demo.com", "password": "Password123!"})
    assert res.status_code == 200
    # Stores res.json() in body.
    body = res.json()
    # Asserts that body['success'] is True is true.
    assert body["success"] is True
    # Asserts that body['data']['token'] is true.
    assert body["data"]["token"]
    # Asserts that body['data']['role'] == 'PM' is true.
    assert body["data"]["role"] == "PM"


# Defines the test health endpoint function; arguments: client.
def test_health_endpoint(client):
    # Stores client.get('/healthz') in response.
    response = client.get("/healthz")
    # Asserts that response.status_code == 200 is true.
    assert response.status_code == 200
    # Asserts that response.json() == {'status': 'ok'} is true.
    assert response.json() == {"status": "ok"}


# Defines the test login bad credentials function; arguments: client.
def test_login_bad_credentials(client):
    # Stores client.post('/api/auth/login', json={'email': 'hr@demo.com', 'password': 'wrong'}) in res.
    res = client.post("/api/auth/login", json={"email": "hr@demo.com", "password": "wrong"})
    # Asserts that res.status_code == 401 is true.
    assert res.status_code == 401
    # Asserts that res.json()['message'] == 'Invalid email or password' is true.
    assert res.json()["message"] == "Invalid email or password"


# Defines the test requires auth function; arguments: client.
def test_requires_auth(client):
    # Stores client.get('/api/bgv-requests') in res.
    res = client.get("/api/bgv-requests")
    assert res.status_code == 401


# Defines the test create update and history function; arguments: client.
def test_create_update_and_history(client):
    # Stores {'Authorization': f'Bearer {_token(client)}'} in headers.
    headers = {"Authorization": f"Bearer {_token(client)}"}

    # Stores client.post('/api/bgv-requests', json=VALID_PAYLOAD, headers=headers) in created.
    created = client.post("/api/bgv-requests", json=VALID_PAYLOAD, headers=headers)
    # Asserts that created.status_code == 201 is true.
    assert created.status_code == 201
    # Stores created.json() in body.
    body = created.json()
    assert body["success"] is True
    # Stores body['data']['id'] in request_id.
    request_id = body["data"]["id"]
    # Asserts that body['data']['psNumber'] == '12345' is true.
    assert body["data"]["psNumber"] == "12345"
    # Asserts that body['data']['priority'] == 'NORMAL' is true.
    assert body["data"]["priority"] == "NORMAL"
    # Asserts that isinstance(body['data']['createdAt'], int) is true.
    assert isinstance(body["data"]["createdAt"], int)

    # Stores client.get('/api/bgv-requests/history/candidate/CAND-1', headers=headers) in hist.
    hist = client.get("/api/bgv-requests/history/candidate/CAND-1", headers=headers)
    # Asserts that hist.status_code == 200 is true.
    assert hist.status_code == 200
    # Stores [h['action'] for h in hist.json()['data']] in actions.
    actions = [h["action"] for h in hist.json()["data"]]
    # Asserts that 'CREATE' in actions is true.
    assert "CREATE" in actions

    # Stores client.put(f'/api/bgv-requests/{request_id}', json={**VALID_PAYLOAD, 'status': 'APPROVED', 'interimStatus': 'In Review', in updated.
    updated = client.put(
        f"/api/bgv-requests/{request_id}",
        json={
            **VALID_PAYLOAD,
            "status": "APPROVED",
            "interimStatus": "In Review",
            "interimDate": "2024-02-01",
            "finalBgvStatus": "Clear",
            "finalBgvDate": "2024-02-15",
        },
        headers=headers,
    )
    # Asserts that updated.status_code == 200 is true.
    assert updated.status_code == 200
    # Asserts that updated.json()['data']['status'] == 'APPROVED' is true.
    assert updated.json()["data"]["status"] == "APPROVED"

    # Stores client.get('/api/bgv-requests/history/candidate/CAND-1', headers=headers) in hist2.
    hist2 = client.get("/api/bgv-requests/history/candidate/CAND-1", headers=headers)
    # Stores next((h for h in hist2.json()['data'] if h['action'] == 'UPDATE')) in update_snapshot.
    update_snapshot = next(h for h in hist2.json()["data"] if h["action"] == "UPDATE")
    # Asserts that update_snapshot['interimStatus'] == 'In Review' is true.
    assert update_snapshot["interimStatus"] == "In Review"
    # Asserts that update_snapshot['finalBgvStatus'] == 'Clear' is true.
    assert update_snapshot["finalBgvStatus"] == "Clear"


# Defines the test duplicate candidate function; arguments: client.
def test_duplicate_candidate(client):
    headers = {"Authorization": f"Bearer {_token(client)}"}
    # Stores {**VALID_PAYLOAD, 'psNumber': '999', 'candidateId': 'DUP-1', 'resourcePsNo': None} in payload.
    payload = {**VALID_PAYLOAD, "psNumber": "999", "candidateId": "DUP-1", "resourcePsNo": None}
    # Stores client.post('/api/bgv-requests', json=payload, headers=headers) in first.
    first = client.post("/api/bgv-requests", json=payload, headers=headers)
    # Asserts that first.status_code == 201 is true.
    assert first.status_code == 201
    # Stores client.post('/api/bgv-requests', json=payload, headers=headers) in dup.
    dup = client.post("/api/bgv-requests", json=payload, headers=headers)
    # Asserts that dup.status_code == 409 is true.
    assert dup.status_code == 409
    # Asserts that 'already exists' in dup.json()['message'] is true.
    assert "already exists" in dup.json()["message"]


# Defines the test validation error function; arguments: client.
def test_validation_error(client):
    headers = {"Authorization": f"Bearer {_token(client)}"}
    # Stores {**VALID_PAYLOAD, 'psNumber': 'not-numeric'} in bad.
    bad = {**VALID_PAYLOAD, "psNumber": "not-numeric"}
    # Stores client.post('/api/bgv-requests', json=bad, headers=headers) in res.
    res = client.post("/api/bgv-requests", json=bad, headers=headers)
    # Asserts that res.status_code == 400 is true.
    assert res.status_code == 400
    body = res.json()
    # Asserts that body['message'] == 'Validation failed' is true.
    assert body["message"] == "Validation failed"
    # Asserts that 'psNumber' in body['errors'] is true.
    assert "psNumber" in body["errors"]


# Defines the test not found function; arguments: client.
def test_not_found(client):
    headers = {"Authorization": f"Bearer {_token(client)}"}
    # Stores client.get('/api/bgv-requests/does-not-exist', headers=headers) in res.
    res = client.get("/api/bgv-requests/does-not-exist", headers=headers)
    # Asserts that res.status_code == 404 is true.
    assert res.status_code == 404


# Defines the test country mapping function; arguments: client.
def test_country_mapping(client):
    headers = {"Authorization": f"Bearer {_token(client)}"}
    # Stores client.get('/api/bgv-requests/config/country-georegion-mapping', headers=headers) in res.
    res = client.get("/api/bgv-requests/config/country-georegion-mapping", headers=headers)
    assert res.status_code == 200
    # Asserts that res.json()['data']['USA'] == 'USA_AND_CANADA' is true.
    assert res.json()["data"]["USA"] == "USA_AND_CANADA"


# Defines the test admin provisions pm and pm cannot access another ps function; arguments: client.
def test_admin_provisions_pm_and_pm_cannot_access_another_ps(client):
    # Stores {'Authorization': f'Bearer {_token(client)}'} in admin_headers.
    admin_headers = {"Authorization": f"Bearer {_token(client)}"}
    # Stores client.post('/api/bgv-requests', json={**VALID_PAYLOAD, 'candidateId': 'SCOPE-1'}, headers=admin_headers) in created.
    created = client.post(
        "/api/bgv-requests",
        json={**VALID_PAYLOAD, "candidateId": "SCOPE-1"},
        headers=admin_headers,
    )
    assert created.status_code == 201
    # Stores created.json()['data']['id'] in request_id.
    request_id = created.json()["data"]["id"]

    # Stores client.post('/api/users', json={'email': 'pm2@example.com', 'password': 'LongEnoughPassword!2', 'firstName': 'Project',  in provisioned.
    provisioned = client.post(
        "/api/users",
        json={
            "email": "pm2@example.com",
            "password": "LongEnoughPassword!2",
            "firstName": "Project",
            "lastName": "Manager",
            "role": "PM",
            "psNumber": "54321",
        },
        headers=admin_headers,
    )
    # Asserts that provisioned.status_code == 201 is true.
    assert provisioned.status_code == 201
    # Asserts that 'passwordHash' not in provisioned.json()['data'] is true.
    assert "passwordHash" not in provisioned.json()["data"]

    # Stores {'Authorization': f'Bearer {_token_for(client, 'pm2@example.com', 'LongEnoughPassword!2')}'} in pm_headers.
    pm_headers = {"Authorization": f"Bearer {_token_for(client, 'pm2@example.com', 'LongEnoughPassword!2')}"}
    # Stores client.get('/api/bgv-requests', headers=pm_headers) in own.
    own = client.get("/api/bgv-requests", headers=pm_headers)
    # Asserts that own.status_code == 200 is true.
    assert own.status_code == 200
    # Asserts that own.json()['data'] == [] is true.
    assert own.json()["data"] == []

    # Stores client.get('/api/bgv-requests/ps/12345', headers=pm_headers) in other_ps.
    other_ps = client.get("/api/bgv-requests/ps/12345", headers=pm_headers)
    # Asserts that other_ps.status_code == 403 is true.
    assert other_ps.status_code == 403
    # Stores client.put(f'/api/bgv-requests/{request_id}', json={**VALID_PAYLOAD, 'status': 'APPROVED'}, headers=pm_headers) in update.
    update = client.put(
        f"/api/bgv-requests/{request_id}",
        json={**VALID_PAYLOAD, "status": "APPROVED"},
        headers=pm_headers,
    )
    # Asserts that update.status_code == 403 is true.
    assert update.status_code == 403

    # Stores client.post('/api/bgv-requests', json={**VALID_PAYLOAD, 'psNumber': '12345', 'candidateId': 'FORGED'}, headers=pm_header in forged.
    forged = client.post(
        "/api/bgv-requests",
        json={**VALID_PAYLOAD, "psNumber": "12345", "candidateId": "FORGED"},
        headers=pm_headers,
    )
    # Asserts that forged.status_code == 403 is true.
    assert forged.status_code == 403

    # Stores client.post('/api/bgv-requests', json={**VALID_PAYLOAD, 'psNumber': '54321', 'candidateId': 'PM-OWN'}, headers=pm_header in own_request.
    own_request = client.post(
        "/api/bgv-requests",
        json={**VALID_PAYLOAD, "psNumber": "54321", "candidateId": "PM-OWN"},
        headers=pm_headers,
    )
    # Asserts that own_request.status_code == 201 is true.
    assert own_request.status_code == 201
    # Stores client.get('/api/bgv-requests', headers=pm_headers) in own_records.
    own_records = client.get("/api/bgv-requests", headers=pm_headers)
    # Asserts that [record['candidateId'] for record in own_records.json()['data']] == ['PM-OWN'] is true.
    assert [record["candidateId"] for record in own_records.json()["data"]] == ["PM-OWN"]


# Defines the test pmo admin is scoped to organization function; arguments: client.
def test_pmo_admin_is_scoped_to_organization(client):
    admin_headers = {"Authorization": f"Bearer {_token(client)}"}
    # Stores client.post('/api/bgv-requests', json={**VALID_PAYLOAD, 'candidateId': 'ORG-SCOPE'}, headers=admin_headers) in request.
    request = client.post(
        "/api/bgv-requests",
        json={**VALID_PAYLOAD, "candidateId": "ORG-SCOPE"},
        headers=admin_headers,
    )
    # Asserts that request.status_code == 201 is true.
    assert request.status_code == 201

    with Session(engine) as session:
        # Stores Organization(name='Other Organization') in organization.
        organization = Organization(name="Other Organization")
        session.add(organization)
        session.commit()
        # Executes session.refresh(organization).
        session.refresh(organization)
        # Stores User(email='other-admin@example.com', password_hash=hash_password('LongEnoughPassword!3'), first_name='Other', last_name in user.
        user = User(
            email="other-admin@example.com",
            password_hash=hash_password("LongEnoughPassword!3"),
            first_name="Other",
            last_name="Admin",
            role=UserRole.PMO_ADMIN.value,
            organization_id=organization.id,
            enabled=True,
        )
        session.add(user)
        session.commit()

    # Stores {'Authorization': f'Bearer {_token_for(client, 'other-admin@example.com', 'LongEnoughPassword!3')}'} in other_admin_headers.
    other_admin_headers = {
        "Authorization": f"Bearer {_token_for(client, 'other-admin@example.com', 'LongEnoughPassword!3')}"
    }
    # Stores client.get('/api/bgv-requests', headers=other_admin_headers) in all_requests.
    all_requests = client.get("/api/bgv-requests", headers=other_admin_headers)
    # Asserts that all_requests.status_code == 200 is true.
    assert all_requests.status_code == 200
    # Asserts that all_requests.json()['data'] == [] is true.
    assert all_requests.json()["data"] == []
    # Stores client.get(f'/api/bgv-requests/{request.json()['data']['id']}', headers=other_admin_headers) in hidden_request.
    hidden_request = client.get(
        f"/api/bgv-requests/{request.json()['data']['id']}",
        headers=other_admin_headers,
    )
    # Asserts that hidden_request.status_code == 404 is true.
    assert hidden_request.status_code == 404


# Defines the test disabled user cannot login or use an existing token function; arguments: client.
def test_disabled_user_cannot_login_or_use_an_existing_token(client):
    admin_headers = {"Authorization": f"Bearer {_token(client)}"}
    # Stores client.post('/api/users', json={'email': 'disabled@example.com', 'password': 'LongEnoughPassword!4', 'firstName': 'Disab in provisioned.
    provisioned = client.post(
        "/api/users",
        json={
            "email": "disabled@example.com",
            "password": "LongEnoughPassword!4",
            "firstName": "Disabled",
            "lastName": "User",
            "role": "PM",
            "psNumber": "76543",
        },
        headers=admin_headers,
    )
    assert provisioned.status_code == 201
    # Stores {'Authorization': f'Bearer {_token_for(client, 'disabled@example.com', 'LongEnoughPassword!4')}'} in user_headers.
    user_headers = {
        "Authorization": f"Bearer {_token_for(client, 'disabled@example.com', 'LongEnoughPassword!4')}"
    }

    with Session(engine) as session:
        # Stores session.exec(select(User).where(User.email == 'disabled@example.com')).one() in user.
        user = session.exec(select(User).where(User.email == "disabled@example.com")).one()
        # Stores False in user.enabled.
        user.enabled = False
        session.add(user)
        session.commit()

    # Stores client.post('/api/auth/login', json={'email': 'disabled@example.com', 'password': 'LongEnoughPassword!4'}) in denied_login.
    denied_login = client.post(
        "/api/auth/login",
        json={"email": "disabled@example.com", "password": "LongEnoughPassword!4"},
    )
    # Asserts that denied_login.status_code == 401 is true.
    assert denied_login.status_code == 401
    # Stores client.get('/api/bgv-requests', headers=user_headers) in denied_request.
    denied_request = client.get("/api/bgv-requests", headers=user_headers)
    # Asserts that denied_request.status_code == 401 is true.
    assert denied_request.status_code == 401


# Defines the test production settings reject insecure database and jwt defaults function; arguments: none.
def test_production_settings_reject_insecure_database_and_jwt_defaults():
    # Imports ValidationError from pydantic.
    from pydantic import ValidationError

    # Imports Settings from app.config.
    from app.config import Settings

    # Uses the managed context for pytest.raises(ValidationError).
    with pytest.raises(ValidationError):
        # Executes Settings(app_env='production', database_url='sqlite:///./production.sqlite').
        Settings(app_env="production", database_url="sqlite:///./production.sqlite")

    # Stores Settings(app_env='production', database_url='postgresql://db.example.com/bgv', jwt_secret='a-unique-production-secret-wi in production.
    production = Settings(
        app_env="production",
        database_url="postgresql://db.example.com/bgv",
        jwt_secret="a-unique-production-secret-with-more-than-32-characters",
    )
    # Asserts that production.sqlalchemy_database_url.startswith('postgresql+psycopg://') is true.
    assert production.sqlalchemy_database_url.startswith("postgresql+psycopg://")


# Defines the test production bootstrap credentials are complete and strong function; arguments: none.
def test_production_bootstrap_credentials_are_complete_and_strong():
    from pydantic import ValidationError
    from app.config import Settings

    # Stores {'app_env': 'production', 'database_url': 'postgresql://db.example.com/bgv', 'jwt_secret': 'a-unique-production-secret-w in kwargs.
    kwargs = {
        "app_env": "production",
        "database_url": "postgresql://db.example.com/bgv",
        "jwt_secret": "a-unique-production-secret-with-more-than-32-characters",
    }
    with pytest.raises(ValidationError):
        # Executes Settings(**kwargs, bootstrap_admin_email='admin@example.com').
        Settings(**kwargs, bootstrap_admin_email="admin@example.com")
    with pytest.raises(ValidationError):
        # Executes Settings(**kwargs, bootstrap_admin_email='admin@example.com', bootstrap_admin_password='weak').
        Settings(**kwargs, bootstrap_admin_email="admin@example.com", bootstrap_admin_password="weak")
    with pytest.raises(ValidationError):
        # Executes Settings(**kwargs, bootstrap_admin_email='admin@example.com', bootstrap_admin_password='x' * 73).
        Settings(**kwargs, bootstrap_admin_email="admin@example.com", bootstrap_admin_password="x" * 73)


# Defines the test bulk status update is recorded and paged function; arguments: client.
def test_bulk_status_update_is_recorded_and_paged(client):
    headers = {"Authorization": f"Bearer {_token(client)}"}
    # Stores client.post('/api/bgv-requests', json={**VALID_PAYLOAD, 'candidateId': 'BULK-A'}, headers=headers) in first.
    first = client.post(
        "/api/bgv-requests",
        json={**VALID_PAYLOAD, "candidateId": "BULK-A"},
        headers=headers,
    )
    # Stores client.post('/api/bgv-requests', json={**VALID_PAYLOAD, 'psNumber': '98765', 'candidateId': 'BULK-B'}, headers=headers) in second.
    second = client.post(
        "/api/bgv-requests",
        json={**VALID_PAYLOAD, "psNumber": "98765", "candidateId": "BULK-B"},
        headers=headers,
    )
    # Asserts that first.status_code == second.status_code == 201 is true.
    assert first.status_code == second.status_code == 201
    # Stores [first.json()['data']['id'], second.json()['data']['id']] in ids.
    ids = [first.json()["data"]["id"], second.json()["data"]["id"]]

    # Stores client.post('/api/bgv-requests/bulk-status', json={'requestIds': ids, 'status': 'ON_HOLD', 'comment': 'Review requested' in updated.
    updated = client.post(
        "/api/bgv-requests/bulk-status",
        json={"requestIds": ids, "status": "ON_HOLD", "comment": "Review requested"},
        headers=headers,
    )
    # Asserts that updated.status_code == 400 is true.
    assert updated.status_code == 400
    # Asserts that 'Stopped reason' in updated.json()['message'] is true.
    assert "Stopped reason" in updated.json()["message"]

    updated = client.post(
        "/api/bgv-requests/bulk-status",
        json={
            "requestIds": ids,
            "status": "ON_HOLD",
            "comment": "Review requested",
            "stoppedReason": "Awaiting candidate documents",
        },
        headers=headers,
    )
    assert updated.status_code == 200
    # Asserts that updated.json()['data']['updated'] == 2 is true.
    assert updated.json()["data"]["updated"] == 2

    # Stores client.get('/api/bgv-requests?offset=0&limit=1', headers=headers) in page.
    page = client.get("/api/bgv-requests?offset=0&limit=1", headers=headers)
    # Asserts that page.status_code == 200 is true.
    assert page.status_code == 200
    # Asserts that len(page.json()['data']) == 1 is true.
    assert len(page.json()["data"]) == 1
    # Asserts that page.json()['total'] >= 2 is true.
    assert page.json()["total"] >= 2
    # Asserts that page.json()['limit'] == 1 is true.
    assert page.json()["limit"] == 1

    # Iterates over ids and assigns each item to request_id.
    for request_id in ids:
        # Stores client.get(f'/api/bgv-requests/{request_id}', headers=headers) in detail.
        detail = client.get(f"/api/bgv-requests/{request_id}", headers=headers)
        # Asserts that detail.json()['data']['status'] == 'ON_HOLD' is true.
        assert detail.json()["data"]["status"] == "ON_HOLD"
        # Stores client.get(f'/api/bgv-requests/history/candidate/{detail.json()['data']['candidateId']}', headers=headers) in history.
        history = client.get(
            f"/api/bgv-requests/history/candidate/{detail.json()['data']['candidateId']}",
            headers=headers,
        )
        # Asserts that 'STATUS_CHANGE' in [entry['action'] for entry in history.json()['data']] is true.
        assert "STATUS_CHANGE" in [entry["action"] for entry in history.json()["data"]]
