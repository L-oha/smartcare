# System design

React and TypeScript provide the browser interface. The production image builds React with Vite and serves it with FastAPI on the same origin as the API. SQLModel maps application data to SQLite by default and supports PostgreSQL via the database URL.

```mermaid
flowchart LR
    B[Browser] --> A["FastAPI and React build"]
    A --> D[(SmartCare database)]
    A --> M["OpenAI Responses API, optional ranker"]
```

```mermaid
erDiagram
    USER ||--o{ APPOINTMENT : books
    PROVIDER ||--o{ SLOT : offers
    SLOT ||--o{ APPOINTMENT : records
```

Booking conditionally claims a future, available slot and writes the appointment in the same transaction. Cancellation marks the appointment and releases the slot. Appointment history is scoped to the signed-in user. The administrator role is assigned through deployment configuration. The [Milestone 3 diagrams](diagrams/README.md) describe the earlier design, which included a separate provider dashboard.
