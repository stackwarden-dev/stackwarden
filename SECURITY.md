# Security policy

stackwarden gives a language model the ability to act on a host. Access to the
Docker socket is equivalent to root on that host, so security reports are taken
seriously.

## Reporting a vulnerability

Do not open a public issue. Use GitHub's private reporting instead:
open the repository's **Security** tab and choose **Report a vulnerability**.

Please include what you found, how to reproduce it, and what an attacker could
do with it. You can expect an acknowledgement within seven days.

## Scope

In scope:

- a way to make a tool run with a lower risk tier than it declares, or to skip
  approval;
- argument or command injection through values supplied by the model;
- content in tool output, such as container logs, causing an action the
  operator did not approve;
- leaking the API key or other configuration.

Out of scope:

- the fact that an approved action does what it says;
- the operator pointing stackwarden at an endpoint they do not trust;
- vulnerabilities in Docker or in the model server.

## Supported versions

Only the latest release receives fixes while the project is below version 1.0.

The design reasoning behind these boundaries is in
[docs/safety.md](docs/safety.md).
