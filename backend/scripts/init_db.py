"""Initialize DataStudioDB: create datastudio_app schema, tables, and datastudio_readonly role."""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import text
from app.core.config import get_settings
from app.database.connection import app_engine
from app.database.models import Base

settings = get_settings()


async def init_db() -> None:
    async with app_engine.begin() as conn:
        # 1. Create dedicated app schema
        await conn.execute(text(f"CREATE SCHEMA IF NOT EXISTS {settings.APP_DB_SCHEMA}"))
        await conn.run_sync(Base.metadata.create_all)

        # 2. Create read-only role for AI-generated SQL
        ro_user = settings.READONLY_DATABASE_USER
        ro_pw = settings.READONLY_DATABASE_PASSWORD
        if ro_user and ro_user != settings.DATABASE_USER:
            exists = await conn.execute(
                text("SELECT 1 FROM pg_roles WHERE rolname = :rolname"),
                {"rolname": ro_user},
            )
            escaped_pw = ro_pw.replace("'", "''")
            if not exists.scalar():
                await conn.execute(
                    text(f"CREATE ROLE {ro_user} WITH LOGIN PASSWORD '{escaped_pw}'")
                )
                print(f"Created read-only role: {ro_user}")
            else:
                await conn.execute(
                    text(f"ALTER ROLE {ro_user} WITH PASSWORD '{escaped_pw}'")
                )
                print(f"Updated password for read-only role: {ro_user}")

            # Grant read-only access to allowed business schemas, revoke access to app schema
            await conn.execute(text(f'GRANT CONNECT ON DATABASE "{settings.DATABASE_NAME}" TO {ro_user}'))
            await conn.execute(text(f"REVOKE ALL ON SCHEMA {settings.APP_DB_SCHEMA} FROM {ro_user}"))
            await conn.execute(text(f"REVOKE ALL ON SCHEMA {settings.APP_DB_SCHEMA} FROM PUBLIC"))

            for schema in settings.allowed_schemas_list:
                await conn.execute(text(f"GRANT USAGE ON SCHEMA {schema} TO {ro_user}"))
                await conn.execute(text(f"GRANT SELECT ON ALL TABLES IN SCHEMA {schema} TO {ro_user}"))
                await conn.execute(
                    text(f"ALTER DEFAULT PRIVILEGES IN SCHEMA {schema} GRANT SELECT ON TABLES TO {ro_user}")
                )

        # 3. Inspect existing tables in DataStudioDB
        result = await conn.execute(
            text(
                """
                SELECT table_schema, table_name
                FROM information_schema.tables
                WHERE table_schema NOT IN ('pg_catalog', 'information_schema')
                ORDER BY table_schema, table_name
                """
            )
        )
        tables = result.fetchall()
        print("Existing tables in DataStudioDB:")
        for sch, tbl in tables:
            print(f"  - {sch}.{tbl}")

    await app_engine.dispose()


if __name__ == "__main__":
    asyncio.run(init_db())
