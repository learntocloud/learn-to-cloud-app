Deploy your Journal API publicly on AWS, Azure, or Google Cloud. Choose the
services and deployment tools yourself. A two-tier application and database
architecture is sufficient; no frontend is required.

## Explain it back

Before you start, close the lessons. Write what you learned in this
phase from memory, in your own words. Then check it with the
[verify prompt](/prompts#verify). Fix each gap with the lessons, not with
AI.

## Meet the deployment constraints

1. Expose the API over public HTTPS with a trusted certificate.
2. Keep PostgreSQL on a separate private tier that accepts connections from the
   application tier, not the public internet.
3. Keep management ports private, require authenticated administrative access,
   and keep credentials out of source control and logs.
4. Keep the service running after your administrative session ends and preserve
   journal data across application restarts.
5. Preserve the completed Journal API behavior, including CRUD operations and
   analysis through a live AI service.
6. Estimate costs and configure budget alerts before provisioning.

> [!WARNING]
> The Journal API has no user authentication or data isolation. Use only test
> data and do not store personal or sensitive journal content.

## Submission contract

Submit your public HTTPS base URL below. The verifier makes these requests
without authentication headers and requires direct JSON responses without
redirects:

1. `POST /entries` accepts `work`, `struggle`, and `intention` and returns HTTP
   200 or 201 with a non-empty string `id`, either at the top level or inside
   an `entry` object.
2. `POST /entries/{id}/analyze` returns HTTP 200 within 30 seconds with the
   matching `entry_id`, a `sentiment` of `positive`, `negative`, or `neutral`,
   a non-empty `summary`, and a non-empty `topics` list of non-empty strings.

> [!TIP]
> Automated verification checks entry creation and the analysis response
> contract, not your architecture, database isolation, other CRUD operations,
> or whether a real model produced the response. You are responsible for
> demonstrating the remaining requirements.

> [!WARNING]
> Each request runs once without automatic retries. Analysis through your live
> model may incur a charge. The created entry stays in your journal; the
> verifier does not list or delete entries.

## Record deployment evidence and clean up

After verification passes, update your Journal Starter README with the details
from this deployment:

1. Add an architecture diagram showing public, private, and administrative
   traffic paths.
2. Record the services you selected, expected cost, access controls, AI model
   and safety controls, and evidence that each deployment constraint passed.
3. Identify one limitation you would address before using the system in
   production.
4. Delete resources you do not need for Phase 4 and check your billing dashboard
   for unexpected charges.
