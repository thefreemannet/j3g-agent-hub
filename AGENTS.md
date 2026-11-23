# Agent instructions

This repository is J3G Agent Hub. Build the product described in `docs/`. Do not invent host resources, credentials, or test results.

## Working rules

- Keep changes inside this repository.
- Proxmox, DNS, firewalls, and existing virtual machines change only after an explicit approval for that change.
- VM 107 (`192.168.120.107`) is an Ollama service to call, not a machine to reconfigure. Do not restart or upgrade anything on it.
- VM 112 and `192.168.120.112` are a possible later clone of VM 100. Do not create that clone unless the current request approves it.
- Do not put secrets in source, docs, logs, or git. `.env` stays local. `.env.example` has names and local placeholders only.
- Default the model and search providers to mock. Prune stays off unless `PRUNE_ENABLED=true` and a key is configured.
- PostgreSQL is the production database. Row-level security is defined for PostgreSQL. A SQLite file is only a local stand-in when Docker and PostgreSQL are not installed.

## Git on this share

The folder resolves to `//DENVER/Project_HDD/MultiAiAgents/j3g-agent-hub`. The owner of this project owns that share. Git still requires a one-shot `safe.directory` exception for the UNC path. Do not change global Git settings.
