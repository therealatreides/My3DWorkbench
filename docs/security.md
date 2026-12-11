# Security posture

**Read before exposing the app beyond a trusted LAN.**

* **There is no authentication or per-user accounts** — by design, it is a tool
  for a trusted local network. Anyone who can reach the port can read and write
  data. Do not port-forward it to the internet as-is.
* **Local-network guard (in-app):** every request is checked against the
  client's source IP before any route runs — loopback, RFC 1918, IPv6 ULA and
  link-local addresses are served, anything else (public / globally-routable
  IPs, IPv4-mapped IPv6, unparseable values) is a `403` with the standard
  `{"error": ...}` envelope (`my3d_workbench/netguard.py`). So even a
  port-forward that leaks the port to the internet gets a hard refusal
  instead of read/write access.
* The SQLite file and `uploads/` contain everything — treat them as sensitive.
* All SQL is parameterized, uploads are renamed to random UUIDs and served from
  a directory-scoped endpoint, and all user text is escaped in the UI. Stored
  web links (purchase links) are restricted to `http(s)` at the API boundary,
  so a saved `javascript:`/`data:` value cannot become a stored-XSS vector in
  the clickable link.
* Validation **rejects, it never coerces**: a boolean where a number is
  expected, a non-whole float or out-of-range value in an id, or a value past
  the explicit caps is a `400` with the field named — never a silent fix.
* Every API failure, including unexpected 500s, uses the same
  `{"error": "..."}` JSON envelope, and money values are capped so responses
  stay valid JSON (no raw `Infinity` tokens).
* The API additionally accepts JSON as well as form data, so simple scripts can
  drive it (e.g. `curl -X POST -H 'Content-Type: application/json' …`).

The local-network guard lives in `my3d_workbench/netguard.py` (a pure IP classifier plus the 403 hook). See [Architecture](architecture.md) for where it sits, and [API reference](api.md) for the validation rules.
