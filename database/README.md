# MediBridge Database Assets

- [migrations/001_initial_postgresql.sql](migrations/001_initial_postgresql.sql): Exact PostgreSQL DDL covering all **52 normalized tables** (generated directly from SQLAlchemy 2.0 metadata).
- Alembic migration: `services/api/alembic/versions/0001_initial_schema.py`.
- Synthetic seed generator: `services/api/scripts/seed_dev_data.py`.
- Backup/restore integrity verifier: `scripts/test_backup_restore.py`.

Never commit real patient dumps or production backups to this directory.
