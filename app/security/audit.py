from sqlalchemy.orm import Session

from app.security.models import AuditLog


def log_audit(
    db: Session,
    user_id: int | None,
    action: str,
    resource: str | None,
    status: str,
    details: str | None = None,
) -> None:
    """Store an audit event in the database."""

    audit_entry = AuditLog(
        user_id=user_id,
        action=action,
        resource=resource,
        status=status,
        details=details,
    )

    db.add(audit_entry)
    db.commit()