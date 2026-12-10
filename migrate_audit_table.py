
from sqlalchemy import inspect, text

from app.security.database import engine


def migrate_audit_table():
    inspector = inspect(engine)

    if "audit_logs" not in inspector.get_table_names():
        print("audit_logs table does not exist.")
        return

    columns = {
        column["name"]
        for column in inspector.get_columns("audit_logs")
    }

    obsolete_columns = {
        "username",
        "email",
        "hashed_password",
        "role",
        "is_active",
    }

    if not columns.intersection(obsolete_columns):
        print("Audit table is already correct.")
        return

    with engine.begin() as connection:
        connection.execute(text("""
            CREATE TABLE audit_logs_new (
                id INTEGER PRIMARY KEY,
                user_id INTEGER,
                action VARCHAR(100) NOT NULL,
                resource VARCHAR(255),
                status VARCHAR(20) NOT NULL,
                details VARCHAR(500),
                created_at DATETIME NOT NULL
            )
        """))

        connection.execute(text("""
            INSERT INTO audit_logs_new (
                id, user_id, action, resource,
                status, details, created_at
            )
            SELECT
                id, user_id, action, resource,
                status, details, created_at
            FROM audit_logs
        """))

        connection.execute(text("DROP TABLE audit_logs"))
        connection.execute(text(
            "ALTER TABLE audit_logs_new RENAME TO audit_logs"
        ))

    print("Audit table migration completed successfully.")


if __name__ == "__main__":
    migrate_audit_table()
