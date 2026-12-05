# Vision and roadmap

## What stackwarden is for

One container you run on a homelab box. You connect it to a language model,
local or hosted, and ask for things in plain language:

- "update my jellyfin plugins and restart it"
- "why does the download stack keep restarting?"
- "back up the photo library volumes before I upgrade"
- "which machines are low on disk?"
- "email me if anything stays unhealthy for five minutes, and ask me what to do"
- "every night at three, back up the photo volumes"

It carries out the work through audited tools, asks before it changes
anything, and remembers what it learned about your setup.

It has a second audience: coding agents. The same container gives an agent a
clean workspace, a memory it does not have to carry in its own context, and
other machines to build and test on. The goal in both cases is **headroom**:
the model spends its limited context on the task, not on rediscovering the
environment.

## Constraints that shape everything

1. **Weak hardware and small models are the primary target.** If a feature
   only works with a large hosted model, it is not finished. The rules are in
   [small-models.md](small-models.md).
2. **Local first.** A hosted endpoint is an option, never a requirement.
3. **The operator stays in control.** Risk tiers and approval, described in
   [safety.md](safety.md), apply to every new capability.
4. **One container, few dependencies.** Easy to run, easy to audit.

## Roadmap

Phases are ordered by dependency, not by date. Phase 0 is done. Everything
after it is a plan, and the later phases are proposals that still need design
decisions from the maintainer, listed under each phase.

### Phase 0: foundation (done)

Agent loop, OpenAI-compatible client, risk tiers and approval, four container
tools, configuration, CLI, container image, test suite and CI.

### Phase 1: container operations

- Compose stacks: list, pull, up, recreate, down.
- Image updates: detect newer images, update one service, roll back on failed
  health check.
- `exec` restricted to an allowlist of commands per service.
- Health summary across all containers in one compact call.
- Destructive tools: remove, prune. These always ask.

### Phase 2: recipes and service adapters

Small models are unreliable at long chains of steps. A recipe is a
deterministic procedure written in code that the model selects and
parameterizes, for example `update_plugins(service="jellyfin")`: read the
installed plugins from the service API, install updates, restart, wait for
healthy, report. The model makes one choice; the code does the sequence and
the verification.

- Recipe interface and registry, exposed to the model as ordinary tools.
- First adapter: Jellyfin (plugins, scheduled tasks, library scan).
- Further adapters by demand.

### Phase 3: backups

- Snapshot named volumes and bind mounts to a configured target.
- Automatic snapshot before any recipe that modifies a service.
- Restore, and verification that a backup can actually be read.
- Schedules.

Open decision: backup engine (plain archives, or an existing tool such as
restic or borg driven through a tool).

### Phase 4: two-tier memory

- **Tier 1, working notes.** A small, always-loaded summary with a hard size
  budget: the hosts, the services on them, how they relate, and operator
  preferences. Cheap enough to send with every request.
- **Tier 2, long-term store.** Past incidents and their fixes, service notes,
  documentation snippets, summaries of earlier sessions. Embedded locally and
  retrieved on demand, a few short entries at a time.
- **Automatic upkeep.** After each task the outcome is summarized into tier 2.
  Facts that keep being retrieved are promoted to tier 1; stale tier 1 facts
  are demoted. The operator can read and edit both tiers as plain files.

Open decisions: embedding model and endpoint (the OpenAI-compatible
`/embeddings` route is the default candidate), storage (SQLite is the default
candidate), and the tier 1 budget.

### Phase 5: hosts and remote targets

- Host tools: services, disks, packages, journals, reboots.
- Targets: the local Docker socket, other machines over SSH, and cloud
  machines, all addressed the same way. A request names a target or the
  memory resolves it.
- Per-target risk limits, so a model can be allowed to restart things on one
  box and only read on another.

Open decision: how the container reaches its own host (SSH to the host is the
default candidate, since it keeps the image unprivileged).

### Phase 6: service and web interface

stackwarden becomes a long-running service as well as a command.

- A friendly web interface on localhost: talk to it, see every container and
  host at a glance, approve or deny pending actions, and read what it did and
  why. It must be usable by someone who never opens a terminal.
- A database for everything that has to outlive one request: conversations,
  pending approvals, automations, alert history and the audit log.
- An HTTP API that the web interface, the command line and other tools share.
- An audit log of every tool call with its arguments, approval and result.

Open decisions: the database (SQLite is the default candidate, since it needs
no extra container), how the web interface is built without breaking the
dependency policy, and authentication, which is required even on localhost
because the interface can change the host.

### Phase 7: alerts and automations

- **Alerts that ask a question.** When something goes wrong, stackwarden does
  not only report it. It explains what it found and offers choices, for
  example: "jellyfin has restarted five times in ten minutes after last
  night's update. Roll back, restart once more, or leave it?" You answer from
  the email or the web interface and it carries out your choice.
- **Channels.** Email first. Others, such as push and chat webhooks, by
  demand.
- **Automations in plain language.** "When a container is unhealthy for five
  minutes, restart it and tell me." "Every night at three, back up the photo
  volumes." Each request is turned into an explicit rule with a trigger, a
  condition and an action that you can read, edit, pause and delete in the
  web interface.
- **Schedules.** Cron-style triggers for automations and health checks.
- **Same safety rules.** An automation runs under the risk limit you gave it
  when you created it. Destructive actions never run unattended; they become
  an alert with a question.

Open decisions: how email is sent (SMTP settings supplied by the operator is
the default candidate) and how a reply or link in an alert is authenticated.

### Phase 8: workspace for coding agents

- Expose tools and memory to external coding agents over a standard tool
  protocol, so an agent gets environment knowledge without spending context
  on discovery.
- Isolated build and test workspaces on any target, so other machines act as
  build workers.

Open decision: which protocol to expose first.

## Not planned

- Running without an approval policy.
- Anything that requires a specific model vendor.
