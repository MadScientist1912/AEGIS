# Schema 1

`aegis.store.metadata` is the executable schema definition for this initial local release.
Startup creates missing tables and records version 1 in `schema_migrations`.
Canonical records are append-only application objects; command receipts and a hash-linked audit
stream commit with their domain mutations. SQLite uses `BEGIN IMMEDIATE`; PostgreSQL uses
a workspace advisory transaction lock. Both serialize reservations and fill postings.

Future schema changes require explicit ordered migration scripts before changing a deployed database.
This first slice uses normalized object identities with JSON payloads rather than the final
per-domain relational layout. Database administrators can modify the audit; it is not externally
tamper-proof. The loopback SQLite profile is the tested zero-service local option. PostgreSQL
deployment validation is recorded separately in `docs/BUILD_STATE.md`.
