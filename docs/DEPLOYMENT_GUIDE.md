# Deployment guide

The supported deployment target is a controlled Python service with the repository data volume mounted read-only. Build the environment from `pyproject.toml`/`uv.lock`, run the publication validation, then start the API. No public deployment was performed in this workspace; credentials, HTTPS, domain, and data refresh scheduling remain operator-owned.
