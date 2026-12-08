# Requirements

The IDs below come from the Milestone 3 design report. Status reflects the local final-release candidate. See [testing](testing.md) for evidence and gaps.

| ID | Requirement | Status | Evidence or gap |
| --- | --- | --- | --- |
| FR-01 | Patient registration | Delivered | Registration integration tests cover normalization, invalid input and duplicate email. |
| FR-02 | Authentication | Delivered | Registration then login integration test. The release also accepts surrounding spaces in email. |
| FR-03 | Provider directory | Delivered | test_patient_journey and the local Chromium walkthrough cover provider selection. |
| FR-04 | Slot availability | Delivered | Booking and cancellation integration test checks visibility and reopening. |
| FR-05 | Booking | Delivered | Booking integration test confirms an appointment on an available future slot. |
| FR-06 | No double booking | Partly delivered | Conditional booking update protects slot claims through the booking route. Repeat booking test passes. Concurrent and reschedule coverage pending. |
| FR-07 | Appointment history | Delivered | Patient appointment listing is user scoped. Covered in the booking and cancellation integration test. |
| FR-08 | Cancellation | Delivered | Cancellation integration test verifies the cancelled state and that the slot reopens. |
| FR-09 | AI scheduling | Partly delivered | test_scheduling_intent and test_ai_validates_model_ranking pass. Live OpenAI evaluation pending. |
| FR-10 | AI safety | Partly delivered | Model-error and invalid-ranking tests pass. Assistant returns fixed copy and valid slots only. Broader evaluation pending. |
| FR-11 | Provider dashboard | Dropped | Current frontend ships patient and administrator views. Separate provider workflow deferred. |
| FR-12 | Admin dashboard | Partly delivered | Optional admin account can access a dashboard for counts and appointment activity. Management controls are API-only. |
| FR-13 | Role authorization | Partly delivered | Patient admin-route denial passes. Dedicated provider role has no UI or acceptance evidence. |
| FR-14 | Availability management | Partly delivered | Admin can add slots through the API. Dedicated management UI and workflow test pending. |
| FR-15 | Health endpoint | Delivered | Local health smoke script and prepared image smoke workflow. |
| NFR-01 | Security | Partly delivered | Password hashing and restricted admin provisioning implemented. Public HTTPS, rate limits and security review pending. |
| NFR-02 | Authorization | Partly delivered | Patient and admin access are checked. Complete role and ownership test matrix pending. |
| NFR-03 | Usability | Partly delivered | Local patient workflow available. Three outside-user trials pending. |
| NFR-04 | Performance | Partly delivered | Local slot API served 20/20 requests with four clients. Cloud load evidence pending. |
| NFR-05 | Reliability | Partly delivered | Booking and cancelling covered. Cloud uptime, restore and concurrent workflows need evidence. |
| NFR-06 | Maintainability | Partly delivered | Documentation and a verification workflow prepared. GitHub publication and green remote evidence pending. |
| NFR-07 | Portability | Partly delivered | Docker recipe and persistent local SQLite volume. Final image and public cloud deployment pending. |
| NFR-08 | Testability | Partly delivered | 35 tests pass and backend branch coverage is 83.75%. Remote pipeline evidence pending. |
| NFR-09 | Privacy | Partly delivered | test_ai_validates_model_ranking verifies that source messages stay local. Broader privacy evaluation pending. |
| NFR-10 | Accessibility | Partly delivered | Forms have labels. Keyboard, screen-reader and mobile checks need evidence. |
