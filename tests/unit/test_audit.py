from unittest.mock import MagicMock

from app.security.audit import log_audit
from app.security.models import AuditLog


def test_log_audit_creates_and_saves_entry():
    db = MagicMock()

    log_audit(
        db=db,
        user_id=1,
        action="DOCUMENT_UPLOAD",
        resource="test.pdf",
        status="SUCCESS",
        details="Document uploaded successfully",
    )

    db.add.assert_called_once()

    audit_entry = db.add.call_args[0][0]

    assert isinstance(audit_entry, AuditLog)
    assert audit_entry.user_id == 1
    assert audit_entry.action == "DOCUMENT_UPLOAD"
    assert audit_entry.resource == "test.pdf"
    assert audit_entry.status == "SUCCESS"
    assert audit_entry.details == "Document uploaded successfully"

    db.commit.assert_called_once()


def test_log_audit_supports_unauthenticated_user():
    db = MagicMock()

    log_audit(
        db=db,
        user_id=None,
        action="LOGIN",
        resource=None,
        status="FAILURE",
        details="Invalid credentials",
    )

    audit_entry = db.add.call_args[0][0]

    assert audit_entry.user_id is None
    assert audit_entry.action == "LOGIN"
    assert audit_entry.status == "FAILURE"

    db.commit.assert_called_once()