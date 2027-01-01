# Security policy

This project is an early prototype. Do not include credentials, machine identifiers or private reports in public issues. Report suspected vulnerabilities privately using GitHub private vulnerability reporting if enabled; otherwise open a minimal issue requesting a private contact channel without exploit details.

The toolkit performs read-only inventory by default. Local service probes, installed model listing and report creation require explicit opt-in. Probes use fixed IPv4 loopback addresses and an explicitly local Docker engine; they do not follow redirects, use proxy settings, or load models. No external provider requests are implemented.
