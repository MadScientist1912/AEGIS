from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
from uuid import uuid4

from .memory import validate_record
from .store import DomainError, now


def document_capture(tx, storage, *, source_id, title, content, source_available_at=None, availability_precision="unknown", availability_basis=None,
                     evidence_class="user_entered", data_mode="user_import", source_url=None):
    raw = content.encode("utf-8")
    if not 1 <= len(raw) <= 2_000_000:
        raise DomainError("DOCUMENT_SIZE", "Text captures must be between 1 byte and 2 MB")
    hash = sha256(raw).hexdigest()
    relative = Path("objects") / hash[:2] / hash
    destination = storage / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not destination.exists():
        fd, temporary = tempfile.mkstemp(dir=destination.parent)
        try:
            with os.fdopen(fd, "wb") as output:
                output.write(raw)
                output.flush()
                os.fsync(output.fileno())
            os.replace(temporary, destination)
        finally:
            if Path(temporary).exists():
                Path(temporary).unlink()
    id = str(uuid4())
    record = dict(schema_version="1.0", record_type="document", record_id=id,
        workspace_id=tx.workspace, source_id=source_id, entitlement_id=str(uuid4()),
        logical_key=f"capture/{hash}", source_available_at=source_available_at,
        availability_precision=availability_precision, availability_basis=availability_basis or ("user_attested" if source_available_at else "unknown"),
        received_at=now(), stored_at=now(), revision_of=None, provenance_ids=[], evidence_class=evidence_class,
        data_mode=data_mode, title=title, source_url=source_url or f"urn:aegis:capture:{hash}", content_hash=hash, content_path=str(relative).replace("\\", "/"),
        mime_type="text/plain", language="en", extraction_version="text-v1", entity_ids=[])
    validate_record(tx, record)
    stored=tx.put("record", dict(record, id=id, content_text=content), immutable=True)
    tx.audit("CaptureStored",dict(record_id=id, content_hash=hash, source_id=source_id, bytes=len(raw)))
    return stored
