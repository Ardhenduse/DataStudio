"""Seed realistic relational business tables in DataStudioDB `public` schema for analytics."""

import asyncio
import random
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import text
from app.core.config import get_settings
from app.database.connection import app_engine

settings = get_settings()


async def seed_business_tables() -> None:
    ddl_statements = [
        """
        CREATE TABLE IF NOT EXISTS public.regions (
            region_id SERIAL PRIMARY KEY,
            region_name VARCHAR(80) NOT NULL UNIQUE,
            country VARCHAR(80) NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS public.customers (
            customer_id SERIAL PRIMARY KEY,
            full_name VARCHAR(120) NOT NULL,
            email VARCHAR(180) NOT NULL UNIQUE,
            segment VARCHAR(40) NOT NULL,
            region_id INTEGER NOT NULL REFERENCES public.regions(region_id),
            created_at DATE NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS public.employees (
            employee_id SERIAL PRIMARY KEY,
            full_name VARCHAR(120) NOT NULL,
            department VARCHAR(80) NOT NULL,
            role_title VARCHAR(80) NOT NULL,
            region_id INTEGER NOT NULL REFERENCES public.regions(region_id),
            hire_date DATE NOT NULL,
            salary NUMERIC(10, 2) NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS public.products (
            product_id SERIAL PRIMARY KEY,
            sku VARCHAR(40) NOT NULL UNIQUE,
            product_name VARCHAR(140) NOT NULL,
            category VARCHAR(60) NOT NULL,
            unit_price NUMERIC(10, 2) NOT NULL,
            stock_qty INTEGER NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS public.orders (
            order_id SERIAL PRIMARY KEY,
            customer_id INTEGER NOT NULL REFERENCES public.customers(customer_id),
            employee_id INTEGER NOT NULL REFERENCES public.employees(employee_id),
            order_date DATE NOT NULL,
            status VARCHAR(30) NOT NULL,
            total_amount NUMERIC(12, 2) NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS public.order_items (
            order_item_id SERIAL PRIMARY KEY,
            order_id INTEGER NOT NULL REFERENCES public.orders(order_id) ON DELETE CASCADE,
            product_id INTEGER NOT NULL REFERENCES public.products(product_id),
            quantity INTEGER NOT NULL,
            unit_price NUMERIC(10, 2) NOT NULL,
            line_total NUMERIC(12, 2) NOT NULL
        )
        """,
        """
        CREATE TABLE IF NOT EXISTS public.payments (
            payment_id SERIAL PRIMARY KEY,
            order_id INTEGER NOT NULL REFERENCES public.orders(order_id) ON DELETE CASCADE,
            payment_date DATE NOT NULL,
            payment_method VARCHAR(40) NOT NULL,
            payment_status VARCHAR(30) NOT NULL,
            amount NUMERIC(12, 2) NOT NULL
        )
        """,
    ]
    async with app_engine.begin() as conn:
        for stmt in ddl_statements:
            await conn.execute(text(stmt))

        # Skip if already seeded
        existing_count = (await conn.execute(text("SELECT COUNT(*) FROM public.customers"))).scalar_one()
        if existing_count > 0:
            print(f"Business tables already seeded ({existing_count} customers). Ensuring read-only grants.")
        else:
            random.seed(42)
            # Regions
            regions = [
                ("North America", "United States"),
                ("Europe", "Germany"),
                ("Asia Pacific", "India"),
                ("Latin America", "Brazil"),
                ("Middle East", "UAE"),
            ]
            for name, country in regions:
                await conn.execute(
                    text("INSERT INTO public.regions (region_name, country) VALUES (:n, :c)"),
                    {"n": name, "c": country},
                )

            # Employees (15)
            depts = ["Sales", "Enterprise", "Account Management", "Solutions"]
            titles = ["Account Executive", "Senior AE", "Sales Manager", "Solutions Specialist"]
            first_names = ["Aarav", "Elena", "Marcus", "Priya", "Liam", "Sofia", "Noah", "Maya", "Lucas", "Ananya", "Ethan", "Chloe", "Rohan", "Nora", "Daniel"]
            last_names = ["Sharma", "Vance", "Chen", "Patel", "O'Connor", "Müller", "Silva", "Al-Mansoor", "Kim", "Brooks", "Garcia", "Wright", "Mehta", "Jensen", "Foster"]
            for i in range(15):
                await conn.execute(
                    text(
                        """
                        INSERT INTO public.employees (full_name, department, role_title, region_id, hire_date, salary)
                        VALUES (:fn, :dept, :title, :rid, :hd, :sal)
                        """
                    ),
                    {
                        "fn": f"{first_names[i]} {last_names[i]}",
                        "dept": depts[i % len(depts)],
                        "title": titles[i % len(titles)],
                        "rid": (i % 5) + 1,
                        "hd": date(2022, 1, 15) + timedelta(days=i * 45),
                        "sal": 65000 + (i % 5) * 12500,
                    },
                )

            # Customers (30)
            segments = ["Enterprise", "Mid-Market", "SMB"]
            cust_first = ["Apex", "Nova", "Vertex", "Horizon", "Pulse", "Summit", "Beacon", "Vanguard", "Stratos", "Cobalt",
                          "Nimbus", "Aurora", "Quantum", "Zenith", "Meridian", "Atlas", "Catalyst", "Helios", "Orion", "Prism",
                          "Solstice", "Titan", "Echo", "Vector", "Lumen", "Crest", "Flux", "Core", "Nexus", "Sierra"]
            cust_last = ["Systems", "Analytics", "Labs", "Retail", "Logistics", "Health", "FinTech", "Cloud", "Media", "Industries"]
            for i in range(30):
                cname = f"{cust_first[i]} {cust_last[i % len(cust_last)]}"
                email = f"contact@{cust_first[i].lower()}{i+1}.example.com"
                await conn.execute(
                    text(
                        """
                        INSERT INTO public.customers (full_name, email, segment, region_id, created_at)
                        VALUES (:fn, :em, :seg, :rid, :ca)
                        """
                    ),
                    {
                        "fn": cname,
                        "em": email,
                        "seg": segments[i % len(segments)],
                        "rid": (i % 5) + 1,
                        "ca": date(2024, 1, 10) + timedelta(days=i * 18),
                    },
                )

            # Products (16, last 2 intentionally never ordered for "never been ordered" queries)
            products = [
                ("SKU-101", "DataPipeline Pro License", "Software", 1200.00, 150),
                ("SKU-102", "Cloud Warehouse Connector", "Software", 450.00, 300),
                ("SKU-103", "Real-Time Stream Engine", "Software", 1800.00, 80),
                ("SKU-104", "BI Dashboard Suite", "Analytics", 650.00, 220),
                ("SKU-105", "AI SQL Copilot Add-on", "AI", 890.00, 190),
                ("SKU-106", "Enterprise Governance Pack", "Security", 1500.00, 95),
                ("SKU-107", "Audit & Compliance Vault", "Security", 950.00, 120),
                ("SKU-108", "Dedicated Support SLA", "Services", 2400.00, 50),
                ("SKU-109", "Onboarding Workshop", "Services", 1100.00, 40),
                ("SKU-110", "Schema Migration Toolkit", "Software", 350.00, 250),
                ("SKU-111", "Edge Cache Node", "Infrastructure", 720.00, 110),
                ("SKU-112", "Vector Index Module", "AI", 1350.00, 85),
                ("SKU-113", "Anomaly Alerting Engine", "Analytics", 580.00, 175),
                ("SKU-114", "Multi-Region Sync", "Infrastructure", 1600.00, 60),
                ("SKU-115", "Legacy Tape Archiver", "Infrastructure", 490.00, 15),
                ("SKU-116", "Experimental Quantum Adapter", "AI", 4999.00, 5),
            ]
            for sku, pname, cat, price, stock in products:
                await conn.execute(
                    text(
                        """
                        INSERT INTO public.products (sku, product_name, category, unit_price, stock_qty)
                        VALUES (:sku, :pn, :cat, :up, :sq)
                        """
                    ),
                    {"sku": sku, "pn": pname, "cat": cat, "up": price, "sq": stock},
                )

            # Orders (140 orders across 2025-2026)
            statuses = ["completed", "completed", "completed", "processing", "shipped", "cancelled"]
            methods = ["credit_card", "wire_transfer", "ach", "invoice"]
            start_d = date(2025, 1, 1)

            for i in range(140):
                cust_id = 1 + (i % 25)  # Some customers get 6+ orders, some get 0-5
                if i < 20:
                    cust_id = 1 + (i % 3)  # Top 3 customers get extra orders
                emp_id = 1 + (i % 15)
                order_dt = start_d + timedelta(days=int(i * 4.9))
                status_val = statuses[i % len(statuses)]

                # Pick 1 to 3 items from first 14 products (leaving 15 & 16 unordered)
                num_items = 1 + (i % 3)
                chosen_prods = random.sample(range(1, 15), num_items)
                order_total = 0.0
                items_to_insert = []
                for pid in chosen_prods:
                    qty = 1 + (i + pid) % 4
                    uprice = products[pid - 1][3]
                    ltotal = round(qty * uprice, 2)
                    order_total += ltotal
                    items_to_insert.append((pid, qty, uprice, ltotal))

                order_res = await conn.execute(
                    text(
                        """
                        INSERT INTO public.orders (customer_id, employee_id, order_date, status, total_amount)
                        VALUES (:cid, :eid, :od, :st, :ta)
                        RETURNING order_id
                        """
                    ),
                    {
                        "cid": cust_id,
                        "eid": emp_id,
                        "od": order_dt,
                        "st": status_val,
                        "ta": round(order_total, 2),
                    },
                )
                order_id = order_res.scalar_one()

                for pid, qty, uprice, ltotal in items_to_insert:
                    await conn.execute(
                        text(
                            """
                            INSERT INTO public.order_items (order_id, product_id, quantity, unit_price, line_total)
                            VALUES (:oid, :pid, :qty, :up, :lt)
                            """
                        ),
                        {"oid": order_id, "pid": pid, "qty": qty, "up": uprice, "lt": ltotal},
                    )

                pay_status = "refunded" if status_val == "cancelled" else "paid"
                await conn.execute(
                    text(
                        """
                        INSERT INTO public.payments (order_id, payment_date, payment_method, payment_status, amount)
                        VALUES (:oid, :pd, :pm, :ps, :amt)
                        """
                    ),
                    {
                        "oid": order_id,
                        "pd": order_dt + timedelta(days=1),
                        "pm": methods[i % len(methods)],
                        "ps": pay_status,
                        "amt": round(order_total, 2),
                    },
                )

            print("Seeded 5 regions, 15 employees, 30 customers, 16 products, and 140 orders with items & payments.")

        # Grant SELECT on all public tables to datastudio_readonly
        ro_user = settings.READONLY_DATABASE_USER
        if ro_user:
            await conn.execute(text(f"GRANT USAGE ON SCHEMA public TO {ro_user}"))
            await conn.execute(text(f"GRANT SELECT ON ALL TABLES IN SCHEMA public TO {ro_user}"))

    await app_engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed_business_tables())
