# KYRO.RIP revival

Independent directory backend; existing portfolio and hosting remain untouched.

## API contract (proposed)
- GET /api/categories
- GET /api/resources?q=&category=&limit=&offset=
- GET /api/resources/:slug
- POST /api/submissions (future, rate limited and moderated)

Only approved, lawful resources should be published. No automatic fetching of submitted URLs. Validate URLs, escape user content, and keep moderation credentials server-side.

Original directory entries and exact feature list have not been recovered. Do not label new entries as historical.
