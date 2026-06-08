# Security Policy

Stock Pulse is a personal project distributed under the MIT License with no
warranty. Security fixes are best-effort and are not guaranteed.

## Reporting a vulnerability

**Please do not open a public GitHub issue for security problems.**

If you discover a security vulnerability in this codebase, report it
privately via GitHub's
[private vulnerability reporting](https://docs.github.com/en/code-security/security-advisories/guidance-on-reporting-and-writing/privately-reporting-a-security-vulnerability):

1. Open the repository's **Security** tab.
2. Click **Report a vulnerability**.
3. Include a clear description, reproduction steps, the affected version
   (`stock-pulse --version`), and any proof-of-concept that helps triage.

Acknowledgement is best-effort. There is no SLA. If you need a guaranteed
response timeline, please fork the project and maintain your own copy.

## Out of scope

- Issues caused by malicious or compromised dependencies — please report
  those upstream (e.g. PySide6, yfinance).
- Local privilege escalation when an attacker already has full access to
  the user's account on the host machine.
- Social-engineering attacks against users.

## Cryptography & secrets

Stock Pulse does not transmit user credentials and does not store any
secrets. The configuration file at `~/.config/stock-pulse/config.toml`
contains only ticker symbols and display preferences.
