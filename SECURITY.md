# Security policy

Security fixes target the current code on `main`. Older test builds and previous product names have no separate maintenance branch. Use a current checkout while the first signed Papeleo release is in development.

## Report privately

Use **Security → Report a vulnerability** on [GitHub](https://github.com/santiagoflores97/papeleo/security/advisories/new) when available. If the private form is unavailable, open an issue titled **Request a private security contact** with no details. Wait for a private channel before sharing anything sensitive.

Include the version or commit, operating system, affected tool, expected behavior and impact. Describe how to reproduce the problem using generated data. Never send real documents, passwords, keys, raw logs or private paths. Keep exploit details out of public issues and pull requests.

## Limit exposure

- Run the desktop app on loopback only. Other processes on your device can reach it. Quit when finished.
- Use trusted inputs and keep PDF libraries, LibreOffice and Tesseract updated. External converters can access local files and networks. Temporary copies and browser downloads may survive a job.
- Give MCP a dedicated folder containing only files the client may access. Check the client's own privacy settings before connecting it to a model.
- Metadata removal does not redact page contents. Keep originals and review outputs, especially signed PDFs.
- Verify [release signatures and checksums](docs/distribution.md) before installing a distribution. Treat workflow artifacts as test builds.
