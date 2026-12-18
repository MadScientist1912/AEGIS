# Schema 2

The second ordered migration in `aegis.store.migrate` adds `company_positions`. Workspace, immutable portfolio revision and position ID form its primary key. Quantities retain their decimal string representation. The portfolio reader issues a parameterised select after checking the desk and source permissions.

Startup applies the migration and records version 2 in the same transaction under a database lock. An installation can upgrade directly from schema 1. SQLite backup and restore use the same migration. Existing paper accounts, journals, evidence and command receipts keep their identities.
