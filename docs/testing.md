# Testing and traceability

From the repository root, see the [README](../README.md) for dependency setup. In the backend directory, run:

```sh
python -m pytest --cov=app --cov-branch --cov-report=term-missing --cov-report=json
python -m ruff check .
python -m mypy
```

Run `npm ci && npm run build` in frontend. Run `python scripts/smoke.py PUBLIC_HTTPS_URL` from the repository root after deployment.

The release candidate passed 35 backend tests. Branch coverage was 83.75% (67 of 80), above the 70% threshold. The API module covered 84.29% of branches. The scheduling and registration validation modules covered 100%. Ruff and mypy passed in their configured scopes. The frontend build and a Chromium end-to-end walkthrough passed. The local smoke script checked the homepage, API health and revision header.

The local slot endpoint served 20 of 20 requests with four parallel clients, at approximately 30 ms median and 74 ms observed p95. This is a small local check, not a cloud load result. Authorization tests check login rejection, patient access to the admin API and isolation between patient accounts. Hosted security assessment and live model evaluation are pending.

The [requirements matrix](requirements.md) identifies automated tests and available evidence. Run the browser walkthrough against a disposable demo instance using `python scripts/browser_demo.py BASE_URL` after installing Playwright and Chromium. The walkthrough creates a synthetic patient account and books then cancels one slot.

Remote CI results, public HTTPS and three outside-user acceptance sessions are still pending.

## Acceptance test record

Give each of three people outside the team a distinct fictitious account. Ask each person to create an account, sign back in, locate a provider, confirm an appointment, cancel it and check that the original slot is visible again. For the assistant, use “family medicine in the afternoon” and check that displayed slots are bookable. Record what changed after the test.

| Tester | Date, device and network | Tasks and pass/fail by criterion | Problem observed | Change after feedback |
| --- | --- | --- | --- | --- |
| Tester 1 | Pending | Pending | Pending | Pending |
| Tester 2 | Pending | Pending | Pending | Pending |
| Tester 3 | Pending | Pending | Pending | Pending |
