# Euron Open CitationGuard: Python SDK and CLI

Verify a document's citations, and the claims attributed to them, against a running
CitationGuard server.

```python
from citationguard_sdk import CitationGuard

guard = CitationGuard(api_url="http://localhost:5930", api_key="cgk_...", org_id="...")
result = guard.verify(document=open("paper.md").read())
print(result.summary())
```

```
citationguard-cli init
citationguard-cli verify --file paper.md
citationguard-cli verify-doi --doi 10.1000/example
citationguard-cli report export --run-id <run-id> --format csv
```

See the main project's `docs/PLAN.md` for the server side this SDK talks to.
