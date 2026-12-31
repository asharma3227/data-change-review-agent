# Security model

The agent is local-first: it reads only files and Git history from the selected project. It does not make network requests, execute SQL, call a warehouse, or apply proposals automatically.

Potential PII detection is intentionally heuristic. Treat `DCR-015` as a prompt for human classification, not as a compliance decision. Names are split into tokens (on separators and camelCase) and a term such as `email`, `phone` or `ssn` must start a token, so `customerEmail` and `phone_number` match while `classname` or `automobile_type` do not; a name like `customeremail` written as one word is not detected.
