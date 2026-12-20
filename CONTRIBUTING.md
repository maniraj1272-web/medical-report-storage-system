# Contributing to MediBridge

1. Branch from `main` using feature prefixes (`feat/`, `fix/`, `sec/`, `docs/`).
2. Run backend acceptance & security tests before submitting PRs.
3. Run `npm run build` in `apps/web` to verify zero TypeScript/build regressions.
4. Never commit real Protected Health Information (PHI) or credentials.
5. Every new sensitive endpoint must call `require_patient_access` and include negative authorization tests.
