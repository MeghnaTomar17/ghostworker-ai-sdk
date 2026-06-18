from pathlib import Path

from sqlalchemy import create_engine, text

from backend.config.settings import settings


def main() -> None:
    sql_path = Path(__file__).with_name("create_schema.sql")
    if not sql_path.exists():
        raise SystemExit(f"Schema SQL file not found: {sql_path}")

    sql = sql_path.read_text(encoding="utf-8")

    engine = create_engine(settings.sqlalchemy_database_url)
    with engine.begin() as conn:
        conn.execute(text(sql))

    print("Schema executed successfully.")


if __name__ == "__main__":
    main()
