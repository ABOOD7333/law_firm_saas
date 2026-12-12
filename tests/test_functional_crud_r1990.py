import uuid

from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database.database import get_db
from database.models import AccessProfiles, Base, LawCases, LawClients, LawHearings, LawOffices, LawParties
from dependencies import get_current_user
from main import app


async def test_crud_suite():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    test_session = sessionmaker(bind=engine, expire_on_commit=False)
    db = test_session()

    run_id = uuid.uuid4().hex
    office = LawOffices(name=f"CI office {run_id}", subscription_plan="enterprise")
    db.add(office)
    db.commit()
    db.refresh(office)

    user = AccessProfiles(
        name="CI test manager",
        username=f"ci-manager-{run_id}",
        phone=f"050{uuid.uuid4().int % 10_000_000:07d}",
        email=f"ci-manager-{run_id}@example.invalid",
        office_id=office.id,
        role="مدير المكتب",
        is_active=1,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    current_user = [user]

    def override_get_db():
        yield db

    previous_overrides = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = lambda: current_user[0]
    csrf_token = uuid.uuid4().hex
    cookies = {"csrf_token": csrf_token}
    headers = {"X-CSRF-Token": csrf_token}

    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            client_phone = f"050{uuid.uuid4().int % 10_000_000:07d}"
            client_data = {
                "name": f"CI test client {run_id}",
                "phone": client_phone,
                "email": f"ci-client-{run_id}@example.invalid",
                "client_type": "individual",
                "portal_access": "0",
            }
            response = await client.post("/clients/add", data=client_data, cookies=cookies, headers=headers)
            assert response.status_code in [200, 302, 303]

            created_client = db.query(LawClients).filter(
                LawClients.phone == client_phone,
                LawClients.office_id == office.id,
            ).first()
            assert created_client is not None, "Client was not saved in the test database"

            case_title = f"CI test case {run_id}"
            case_data = {
                "title": case_title,
                "case_number": f"CI-{run_id}",
                "client_id": str(created_client.id),
                "case_type_key": "commercial",
                "status_key": "active",
            }
            response = await client.post("/cases/add", data=case_data, cookies=cookies, headers=headers)
            assert response.status_code in [200, 302, 303]

            created_case = db.query(LawCases).filter(
                LawCases.title == case_title,
                LawCases.office_id == office.id,
            ).first()
            assert created_case is not None, "Case was not saved in the test database"

            party_data = {
                "case_id": str(created_case.id),
                "name": f"CI test party {run_id}",
                "role_key": "defendant",
                "party_type": "individual",
            }
            response = await client.post("/parties/add", data=party_data, cookies=cookies, headers=headers)
            assert response.status_code in [200, 302, 303]
            assert db.query(LawParties).filter(
                LawParties.case_id == created_case.id,
                LawParties.office_id == office.id,
            ).first() is not None, "Party was not saved in the test database"

            hearing_data = {
                "case_id": str(created_case.id),
                "title": f"CI test hearing {run_id}",
                "hearing_at": "2030-11-15T10:00",
                "status_key": "scheduled",
                "decision": "CI test decision",
                "lawyer_notes": "CI test note",
            }
            response = await client.post("/hearings/add", data=hearing_data, cookies=cookies, headers=headers)
            assert response.status_code in [200, 302, 303]
            assert db.query(LawHearings).filter(
                LawHearings.case_id == created_case.id,
            ).first() is not None, "Hearing was not saved in the test database"
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous_overrides)
        db.close()
        engine.dispose()
