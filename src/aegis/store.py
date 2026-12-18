"""Durable workspace transactions, command deduplication, and append-only audit."""
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from uuid import uuid4

from sqlalchemy import (Column, Integer, JSON, MetaData, String, Table, Text,
                        UniqueConstraint, create_engine, delete, insert, select, text, update)

metadata = MetaData()
objects = Table("objects", metadata,
    Column("workspace", String, primary_key=True), Column("kind", String, primary_key=True),
    Column("id", String, primary_key=True), Column("body", JSON, nullable=False),
    Column("created_at", String, nullable=False))
commands = Table("commands", metadata,
    Column("workspace", String, primary_key=True), Column("scope", String, primary_key=True),
    Column("key", String, primary_key=True), Column("body_hash", String, nullable=False),
    Column("response", JSON, nullable=False))
events = Table("audit_events", metadata,
    Column("sequence", Integer, primary_key=True, autoincrement=True),
    Column("event_id", String, unique=True, nullable=False), Column("workspace", String, nullable=False),
    Column("event_type", String, nullable=False), Column("at", String, nullable=False),
    Column("payload", JSON, nullable=False), Column("payload_hash", String, nullable=False),
    Column("previous_hash", String, nullable=False), Column("event_hash", String, nullable=False))
migrations = Table("schema_migrations", metadata, Column("version", Integer, primary_key=True))
company_positions = Table("company_positions", metadata,
    Column("workspace", String, primary_key=True), Column("book_revision", String, primary_key=True),
    Column("position_id", String, primary_key=True), Column("instrument", String, nullable=False),
    Column("quantity", String, nullable=False))
SCHEMA_VERSION = 2


def migrate(engine):
    """Apply additive migrations once, including when two local workers open an older store."""
    with engine.connect() as c:
        if engine.dialect.name == "sqlite":
            c.exec_driver_sql("BEGIN IMMEDIATE")
        else:
            c.begin()
            c.execute(text("SELECT pg_advisory_xact_lock(:key)"),
                      {"key": int.from_bytes(sha256(b"aegis/schema").digest()[:8], "big", signed=True)})
        migrations.create(c, checkfirst=True)
        done = set(c.execute(select(migrations.c.version)).scalars())
        if any(v > SCHEMA_VERSION for v in done):
            raise RuntimeError("This database requires a newer AEGIS application.")
        if 1 not in done:
            metadata.create_all(c, tables=[objects, commands, events])
            c.execute(insert(migrations).values(version=1))
        if 2 not in done:
            company_positions.create(c, checkfirst=True)
            c.execute(insert(migrations).values(version=2))
        c.commit()


def now():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def digest(value):
    return sha256(canonical(value).encode()).hexdigest()


class DomainError(Exception):
    def __init__(self, code, detail, status=422):
        self.code, self.detail, self.status = code, detail, status
        super().__init__(detail)


class Transaction:
    def __init__(self, connection, workspace):
        self.c, self.workspace = connection, workspace

    def get(self, kind, id, required=True):
        row = self.c.execute(select(objects.c.body).where(
            objects.c.workspace == self.workspace, objects.c.kind == kind, objects.c.id == id)).first()
        if not row and required:
            raise DomainError("NOT_FOUND", f"{kind} was not found in this workspace", 404)
        return row[0] if row else None

    def list(self, kind):
        return list(self.c.execute(select(objects.c.body).where(
            objects.c.workspace == self.workspace, objects.c.kind == kind)
            .order_by(objects.c.created_at, objects.c.id)).scalars())

    def put(self, kind, body, immutable=False):
        body = json.loads(canonical(body))
        id = body.setdefault("id", str(uuid4()))
        existing = self.get(kind, id, False)
        if existing and immutable:
            if digest(existing) != digest(body):
                raise DomainError("IMMUTABLE_RECORD", "An existing canonical version cannot be overwritten", 409)
            return existing
        if existing:
            self.c.execute(update(objects).where(objects.c.workspace == self.workspace,
                objects.c.kind == kind, objects.c.id == id).values(body=body))
        else:
            self.c.execute(insert(objects).values(workspace=self.workspace, kind=kind, id=id,
                body=body, created_at=now()))
        return body

    def audit(self, event_type, payload):
        previous = self.c.execute(select(events.c.event_hash).where(events.c.workspace == self.workspace)
            .order_by(events.c.sequence.desc()).limit(1)).scalar() or "0" * 64
        event = dict(event_id=str(uuid4()), workspace=self.workspace, event_type=event_type,
                     at=now(), payload=payload, payload_hash=digest(payload), previous_hash=previous)
        event["event_hash"] = digest(event)
        self.c.execute(insert(events).values(**event))
        return event

    def command(self, scope, key, body, function):
        if not key or len(key) > 160:
            raise DomainError("IDEMPOTENCY_KEY_REQUIRED", "Provide an Idempotency-Key header", 400)
        row = self.c.execute(select(commands).where(commands.c.workspace == self.workspace,
            commands.c.scope == scope, commands.c.key == key)).mappings().first()
        if row:
            if row["body_hash"] != digest(body):
                raise DomainError("IDEMPOTENCY_CONFLICT", "This key was already used with different content", 409)
            return row["response"]
        response = function()
        self.c.execute(insert(commands).values(workspace=self.workspace, scope=scope, key=key,
            body_hash=digest(body), response=json.loads(canonical(response))))
        return response


class Store:
    def __init__(self, url):
        self.engine = create_engine(url, connect_args={"check_same_thread": False, "timeout": 30}
                                    if url.startswith("sqlite") else {}, pool_pre_ping=True)
        if self.engine.dialect.name == "sqlite":
            with self.engine.connect() as c:
                c.exec_driver_sql("PRAGMA journal_mode=WAL")
                c.exec_driver_sql("PRAGMA foreign_keys=ON")
        migrate(self.engine)

    @contextmanager
    def transaction(self, workspace):
        with self.engine.connect() as c:
            if self.engine.dialect.name == "sqlite":
                c.exec_driver_sql("BEGIN IMMEDIATE")
            else:
                c.begin()
                lock = int.from_bytes(sha256(workspace.encode()).digest()[:8], "big", signed=True)
                c.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": lock})
            try:
                yield Transaction(c, workspace)
                c.commit()
            except BaseException:
                c.rollback()
                raise

    def audit(self, workspace, after=0):
        with self.engine.connect() as c:
            return [dict(r) for r in c.execute(select(events).where(events.c.workspace == workspace,
                events.c.sequence > after).order_by(events.c.sequence).limit(1000)).mappings()]

    def close(self):
        self.engine.dispose()
