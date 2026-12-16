"""Live integration test against running FastAPI + PostgreSQL DataStudioDB."""

import uuid
import httpx

BASE = "http://127.0.0.1:8000"


def main() -> None:
    with httpx.Client(timeout=30.0) as c:
        # 1. Health
        h = c.get(f"{BASE}/api/health")
        assert h.status_code == 200
        assert h.json()["database"]["status"] == "connected"
        print("1. Health & PostgreSQL: OK")

        # 2. Signup & /auth/me
        email_a = f"alice_{uuid.uuid4().hex[:6]}@example.com"
        s = c.post(
            f"{BASE}/api/auth/signup",
            json={
                "name": "Alice",
                "email": email_a,
                "password": "Password123!",
                "confirm_password": "Password123!",
            },
        )
        assert s.status_code == 201, s.text
        tok_a = s.json()["access_token"]
        ref_a = s.json()["refresh_token"]
        hdr_a = {"Authorization": f"Bearer {tok_a}"}

        me = c.get(f"{BASE}/api/auth/me", headers=hdr_a)
        assert me.status_code == 200 and me.json()["email"] == email_a
        print("2. Signup & /auth/me: OK")

        # 3. Refresh token rotation
        ref = c.post(f"{BASE}/api/auth/refresh", json={"refresh_token": ref_a})
        assert ref.status_code == 200
        hdr_a = {"Authorization": f"Bearer {ref.json()['access_token']}"}
        print("3. Refresh token rotation: OK")

        # 4. Database Explorer
        schemas = c.get(f"{BASE}/api/database/schemas", headers=hdr_a).json()["schemas"]
        assert "public" in schemas and "datastudio_app" not in schemas
        tables = [
            t["table_name"]
            for t in c.get(
                f"{BASE}/api/database/tables?schema_name=public", headers=hdr_a
            ).json()["tables"]
        ]
        assert {
            "customers",
            "orders",
            "order_items",
            "payments",
            "products",
            "regions",
            "employees",
        }.issubset(set(tables))
        cols = c.get(f"{BASE}/api/database/tables/orders/columns", headers=hdr_a).json()[
            "columns"
        ]
        assert any(col["is_primary_key"] for col in cols)
        rels = c.get(
            f"{BASE}/api/database/tables/orders/relationships", headers=hdr_a
        ).json()["relationships"]
        assert len(rels) >= 2
        sample = c.get(
            f"{BASE}/api/database/tables/orders/sample?limit=5", headers=hdr_a
        ).json()
        assert sample["row_count"] == 5
        print("4. Database Explorer (schemas, tables, PK/FK, sample): OK")

        # 5. Read-only SQL security
        bad = c.post(
            f"{BASE}/api/query/execute",
            json={"sql": "DELETE FROM public.orders"},
            headers=hdr_a,
        )
        assert bad.status_code == 400
        bad_app = c.post(
            f"{BASE}/api/query/execute",
            json={"sql": "SELECT * FROM datastudio_app.users"},
            headers=hdr_a,
        )
        assert bad_app.status_code == 400
        good = c.post(
            f"{BASE}/api/query/execute",
            json={
                "sql": (
                    "SELECT r.region_name, SUM(o.total_amount) AS revenue "
                    "FROM public.orders o "
                    "JOIN public.customers c ON c.customer_id = o.customer_id "
                    "JOIN public.regions r ON r.region_id = c.region_id "
                    "GROUP BY r.region_name ORDER BY revenue DESC"
                )
            },
            headers=hdr_a,
        )
        assert good.status_code == 200 and good.json()["row_count"] == 5
        print("5. Read-only SQL Execution & Security: OK")

        # 6. User isolation on conversations & dashboard
        conv = c.post(
            f"{BASE}/api/chat", json={"title": "Regional Sales"}, headers=hdr_a
        ).json()
        email_b = f"bob_{uuid.uuid4().hex[:6]}@example.com"
        tok_b = c.post(
            f"{BASE}/api/auth/signup",
            json={
                "name": "Bob",
                "email": email_b,
                "password": "Password123!",
                "confirm_password": "Password123!",
            },
        ).json()["access_token"]
        assert (
            c.get(
                f"{BASE}/api/chat/{conv['id']}",
                headers={"Authorization": f"Bearer {tok_b}"},
            ).status_code
            == 404
        )
        dash = c.get(f"{BASE}/api/dashboard/summary", headers=hdr_a).json()
        assert dash["total_conversations"] == 1 and dash["database_tables"] >= 7
        print("6. User Isolation & Dashboard Summary: OK")


if __name__ == "__main__":
    main()
