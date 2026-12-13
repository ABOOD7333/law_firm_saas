import uuid
from datetime import date

from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database.database import get_db
from database.models import AccessProfiles, Base, LawCases, LawClients, LawOffices, Invoices
from dependencies import get_current_user
from main import app


async def test_invoices_full_suite():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    test_session = sessionmaker(bind=engine, expire_on_commit=False)
    db = test_session()

    run_id = uuid.uuid4().hex
    office_one = LawOffices(name=f"CI invoice office one {run_id}", subscription_plan="enterprise")
    office_two = LawOffices(name=f"CI invoice office two {run_id}", subscription_plan="enterprise")
    db.add_all([office_one, office_two])
    db.commit()
    db.refresh(office_one)
    db.refresh(office_two)

    user_one = AccessProfiles(
        name="CI invoice manager one",
        username=f"ci-invoice-one-{run_id}",
        phone=f"050{uuid.uuid4().int % 10_000_000:07d}",
        email=f"ci-invoice-one-{run_id}@example.invalid",
        office_id=office_one.id,
        role="مدير المكتب",
        is_active=1,
    )
    user_two = AccessProfiles(
        name="CI invoice manager two",
        username=f"ci-invoice-two-{run_id}",
        phone=f"050{uuid.uuid4().int % 10_000_000:07d}",
        email=f"ci-invoice-two-{run_id}@example.invalid",
        office_id=office_two.id,
        role="مدير المكتب",
        is_active=1,
    )
    client = LawClients(
        office_id=office_one.id,
        name=f"CI invoice client {run_id}",
        phone=f"050{uuid.uuid4().int % 10_000_000:07d}",
        is_deleted=0,
    )
    case = LawCases(
        office_id=office_one.id,
        case_number=f"CI-CASE-{run_id}",
        title=f"CI invoice case {run_id}",
        status_key="active",
        is_deleted=0,
    )
    db.add_all([user_one, user_two, client, case])
    db.commit()
    for record in (user_one, user_two, client, case):
        db.refresh(record)

    current_user = [user_one]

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
        async with AsyncClient(transport=transport, base_url="http://test") as client_http:
            page_res = await client_http.get("/accounting/invoices", cookies=cookies)
            assert page_res.status_code == 200
            assert "الفوترة الإلكترونية" in page_res.text
            assert "إجمالي الفواتير" in page_res.text

            invoice_number = f"CI-INV-{run_id}"
            payload = {
                "client_id": client.id,
                "case_id": case.id,
                "invoice_number": invoice_number,
                "invoice_type": "Simplified",
                "due_date": "2030-11-01",
                "notes": "CI invoice test",
                "items": [
                    {
                        "description": "CI service one",
                        "quantity": 1,
                        "unit_price": 5000.0,
                        "tax_rate": 15.0,
                    },
                    {
                        "description": "CI service two",
                        "quantity": 2,
                        "unit_price": 1500.0,
                        "tax_rate": 15.0,
                    },
                ],
            }
            create_res = await client_http.post(
                "/accounting/api/invoices", json=payload, cookies=cookies, headers=headers
            )
            assert create_res.status_code == 200
            create_data = create_res.json()
            assert create_data["ok"] is True
            invoice_uuid = create_data["uuid"]

            get_res = await client_http.get(
                f"/accounting/api/invoices/{invoice_uuid}", cookies=cookies
            )
            assert get_res.status_code == 200
            get_data = get_res.json()
            assert get_data["ok"] is True
            assert get_data["data"]["invoice_number"] == invoice_number
            assert get_data["data"]["grand_total"] == 9200.0
            assert get_data["data"]["remaining"] == 9200.0

            payment_payload = {
                "amount": 4600.0,
                "payment_method": "Bank Transfer",
                "payment_date": date.today().isoformat(),
                "reference_number": f"CI-PAY-{run_id}",
                "notes": "CI partial payment test",
            }
            pay_res = await client_http.post(
                f"/accounting/api/invoices/{invoice_uuid}/payment",
                json=payment_payload,
                cookies=cookies,
                headers=headers,
            )
            assert pay_res.status_code == 200
            pay_data = pay_res.json()
            assert pay_data["ok"] is True
            assert pay_data["status"] == "Partial"
            assert pay_data["remaining"] == 4600.0

            pdf_res = await client_http.get(
                f"/accounting/invoices/{invoice_uuid}/pdf", cookies=cookies
            )
            assert pdf_res.status_code == 200

            current_user[0] = user_two
            cross_res = await client_http.get(
                f"/accounting/api/invoices/{invoice_uuid}", cookies=cookies
            )
            assert cross_res.status_code in [404, 403, 401, 303]
            current_user[0] = user_one

            delete_res = await client_http.delete(
                f"/accounting/api/invoices/{invoice_uuid}", cookies=cookies, headers=headers
            )
            assert delete_res.status_code == 200
            assert delete_res.json()["ok"] is True
            deleted_invoice = db.query(Invoices).filter(
                Invoices.uuid == invoice_uuid
            ).first()
            assert deleted_invoice is not None and deleted_invoice.is_deleted == 1
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(previous_overrides)
        db.close()
        engine.dispose()
