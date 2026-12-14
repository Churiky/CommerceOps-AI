from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError

from app.models.background_job import BackgroundJob


def test_background_job_constraints_and_active_attempt_index(db_session):
    org_id = uuid4()
    resource_id = uuid4()
    first = BackgroundJob(
        organization_id=org_id,
        job_type="KNOWLEDGE_INDEX",
        resource_id=resource_id,
        document_version=1,
        status="PENDING",
    )
    db_session.add(first)
    db_session.commit()
    assert first.updated_at is not None

    db_session.add(
        BackgroundJob(
            organization_id=org_id,
            job_type="KNOWLEDGE_REINDEX",
            resource_id=resource_id,
            document_version=1,
            status="RUNNING",
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    first.status = "FAILED"
    db_session.commit()
    db_session.add(
        BackgroundJob(
            organization_id=org_id,
            job_type="KNOWLEDGE_REINDEX",
            resource_id=resource_id,
            document_version=1,
            status="PENDING",
        )
    )
    db_session.commit()

    db_session.add(
        BackgroundJob(
            organization_id=uuid4(),
            job_type="KNOWLEDGE_INDEX",
            resource_id=uuid4(),
            retry_count=-1,
        )
    )
    with pytest.raises(IntegrityError):
        db_session.commit()
