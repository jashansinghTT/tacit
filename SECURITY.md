# Security Policy

We take the security of TT-Robotics seriously and appreciate responsible
disclosure of vulnerabilities.

## Reporting a Vulnerability

**Do not report security vulnerabilities through public GitHub Issues.**

Please report them privately through either of the following channels:

- GitHub's [private vulnerability reporting](../../security/advisories/new) for
  this repository, or
- Email to **security@tenstorrent.com**.

Where possible, include:

- A description of the vulnerability and its potential impact
- Steps to reproduce, or a proof of concept
- Affected version(s) (`tt-robotics --version`) and environment details
- Any suggested mitigation

## Response Process

1. **Acknowledgment**: We will acknowledge your report within **2 business days**.
2. **Triage**: We assess the report, determine severity, and confirm the
   affected versions.
3. **Fix development**: We develop and test a fix, keeping you informed of
   progress.
4. **Disclosure**: Once a fix is available, we coordinate public disclosure and
   credit the reporter unless anonymity is requested.

Please give us a reasonable opportunity to address the issue before any public
disclosure.

## Scope

TT-Robotics is built to run on one box inside a plant: the app listens on
127.0.0.1 by default, has no login (the demo personas are not authentication),
and rejects other `Host` headers unless `TT_ROBOTICS_ALLOWED_HOSTS` allows them.
Exposing it beyond the box, or behind a proxy, needs its own access control.
Reports about running it exposed without one are welcome as hardening
suggestions; they are not vulnerabilities in the default setup.
