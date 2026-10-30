# Security policy

ForenSight targets one trusted user on localhost. It has no authentication,
multi-user authorization, or public-service abuse protection. Keep both services
on loopback. Do not upload sensitive files to an untrusted deployment.

Do not disclose vulnerabilities through public issues containing private media,
keys, or exploit-ready payloads. Use GitHub private vulnerability reporting if
enabled for the eventual repository; otherwise contact its maintainer privately
before sending sensitive details. This checkout establishes no reporting address.

Include the affected commit, safe reproduction steps, expected/actual behavior,
and a suggested fix. Never include provider keys in reports or logs.
See [implemented boundaries](docs/SECURITY_PRIVACY.md). Only the latest development
revision is maintained; this project provides no security certification or SLA.
