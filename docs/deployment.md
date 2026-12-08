# Deploy SmartCare on Kamatera

Target: the existing Kamatera Ubuntu VPS. SmartCare uses its own container and database volume and listens on VPS loopback port 18080. A public HTTPS reverse proxy or a named HTTPS tunnel routes to that port. Check which ports and services the VPS already uses before configuring HTTPS.

```mermaid
flowchart LR
    A[GitHub Actions] --> G[GHCR verified image digest]
    A -->|SSH deploy| S[Kamatera SmartCare container]
    G --> S
    P[Public HTTPS proxy] --> S
    S --> D[(SmartCare data volume)]
```

## Bootstrap

1. SSH into the intended VPS. Confirm Docker is available, port 18080 is free, and the deployment identity can use Docker. Use a dedicated SSH credential for CI. Verify the server's SSH host key against the trusted server console before saving it.
2. Create /opt/smartcare with restricted access for the deployment identity. Create /opt/smartcare/runtime.env with mode 0600. Configure a persistent random APP_SECRET, DATABASE_URL set to sqlite:////data/smartcare.db, and SMARTCARE_DEMO_SLOTS set to 1 for the class demo. Optional values are OPENAI_API_KEY, OPENAI_MODEL, SMARTCARE_ADMIN_EMAIL and SMARTCARE_ADMIN_PASSWORD. Enter secrets directly on the VPS.
3. If the GHCR package is private, configure the deployment identity's Docker client with registry pull access. The Actions workflow publishes the digest built and tested on main.
4. Configure an HTTPS hostname to proxy to 127.0.0.1:18080 using the existing web server or a named tunnel. Add an independent host route so existing services can continue on their current routes.
5. Add KAMATERA_HOST, KAMATERA_USER and SMARTCARE_LIVE_URL as GitHub Actions variables. Add KAMATERA_SSH_KEY and KAMATERA_KNOWN_HOSTS as GitHub Actions secrets.
6. Run the workflow from main. It verifies the image, publishes the digest, deploys over SSH and checks both the VPS loopback service and public HTTPS revision. Record the Actions run URL and test from a phone on mobile data.

## Recovery

If the new container fails its local health check, the deploy script restores the previous container and keeps the data volume. For an explicit rollback, run the deployment script with the prior known-good GHCR digest and its commit SHA, then verify the public revision. Back up the data before incompatible schema changes. The public URL and deployment evidence are pending until the workflow completes.
