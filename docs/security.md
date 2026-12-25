# Security model

The agent is local-first: it reads only files and Git history from the selected project. It does not make network requests, execute SQL, call a warehouse, or apply proposals automatically.

Potential PII detection is intentionally heuristic. Treat `DCR-015` as a prompt for human classification, not as a compliance decision.
