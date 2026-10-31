# Security policy

ForenSight targets one trusted user on localhost. It has no authentication,
multi-user authorization, or public-service abuse protection. Keep both services
on loopback. Do not upload sensitive files to an untrusted deployment.

Do not disclose vulnerabilities through public issues containing private media,
keys, or exploit-ready payloads. Use the repository's
[private vulnerability-reporting form](https://github.com/Vasyl-Slyvka/forensight-ai/security/advisories/new).
Private reporting is enabled for this public repository; GitHub sign-in is
required. Do not include private uploads or credentials in the initial report.

Include the affected commit, safe reproduction steps, expected/actual behavior,
and a suggested fix. Never include provider keys in reports or logs.
See [implemented boundaries](docs/SECURITY_PRIVACY.md) and the
[current release audit](docs/FINAL_AUDIT.md). Use the latest released version and
review its documented limitations. Maintenance is best-effort; this project
provides no security certification or SLA.
