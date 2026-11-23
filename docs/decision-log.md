# Decision log

Record only decisions and facts that have been verified, or mark them as stated and not yet checked. Newest entries first.

## 2026-11-22 — Every template can be created

All 48 templates, plus Research Monitor and Custom Research, can be created from the marketplace. Each one returns labeled demo fixtures. The marketplace opens with the steps: choose a template, name the agent, and press Create agent.

## 2026-11-22 — Catalog, schedules, and the remaining product paths

The marketplace has 12 categories and 48 templates. Four reused templates plus Research Monitor and Custom Research are labeled demo because they only return mock fixtures. The other templates are planned and cannot be created or run. Schedules are hourly, daily, or weekly and the worker dispatches due agents. Notifications, workspace invitations, pause, resume, and delete are in the app. Ollama and Prune have provider code and tests, and the live setting stays mock with Prune off. A failed Prune configuration does not switch to another paid model.

## 2026-11-22 — Manual mock search

An agent can be run from the Agents page. The run uses the mock catalog only, stores results in the workspace, and labels them as demo fixtures. A repeat run updates the same result instead of inserting a duplicate. New matches create an in-app notification. Ollama and Prune are not called.

## 2026-11-22 — Account approval and the thefreemannet login

The existing administrator can sign in as `thefreemannet`. New registrations stay pending until that administrator approves them at `/admin/accounts`, which also shows agents, runs, token counts, recorded fees, and the last sign-in. A person sets a new password on `/account`; the password is not stored in the notes.

## 2026-11-22 — Sign-in and the first agent screen

The API on VM 112 now serves `/api/v1` sign-in, the current user, agent templates, and agent create/list. The web app has `/login` and `/agents`. The first admin is `hub-admin@j3gdigital.home.arpa`. Its password is only in `/opt/j3g-agent-hub/initial-admin.txt` on VM 112, mode 600. Private `.home.arpa` addresses are accepted because the email library rejects that reserved suffix. One research-monitor agent, Desk research, was created to confirm the screen.

## 2026-11-22 — Public DNS for the proxy host

GoDaddy zone `j3gdigital.com` now has an A record `agents` pointing at `73.244.173.182`, the same address as the other proxy hosts, with a 600 second TTL. Nginx Proxy Manager still forwards that name to `192.168.120.112:3000`. No TLS certificate was requested.

## 2026-11-22 — Nginx proxy host

Nginx Proxy Manager on `192.168.120.11` now has proxy host `agents.j3gdigital.com` forwarding HTTP to `192.168.120.112:3000`, with websocket support and no TLS certificate. The name does not resolve in DNS yet. No certificate was requested.

## 2026-11-22 — SSH, package update, and first stack

- OpenSSH is enabled and listening on port 22. Login with the existing `thefreemannet` key was checked from this workstation. Root key login also works.
- Package upgrade finished. Three kernel packages, `linux-generic`, `linux-headers-generic`, and `linux-image-generic`, were kept back. The guest was not rebooted.
- The Agent Hub Compose project is at `/opt/j3g-agent-hub` on VM 112. Postgres, Redis, API, worker, scheduler, and web are running. API readiness returned database and Redis connected. The web page at port 3000 reports the API ready.
- Database passwords are only in `/opt/j3g-agent-hub/.env` on the guest. Nginx from the cloned disk still listens on port 80 and was not changed.

## 2026-11-22 — VM 112 resources and Docker

VM 112 was shut down, set to 4 vCPU and 8192 MB RAM, and started again. The guest reports 4 CPUs, about 7.2 GiB RAM, and `192.168.120.112`.

Docker 29.1.3 and Compose 2.40.3 from Ubuntu 26.04 packages are installed and the Docker service is running. No application containers are running. The Agent Hub Compose project is not on the guest yet.

## 2026-11-22 — VM 112 created

A full clone of stopped VM 100 was created as VM **112**, Proxmox name `j3g-agent-hub`. VM 100 was not started or changed. No other virtual machine was reconfigured.

- VM 112 is running. Its address is `192.168.120.112/24`, gateway `192.168.120.1`, DNS `192.168.120.2`, `1.1.1.1`, and `8.8.8.8`.
- Guest hostname is `j3g-agent-hub`. Machine id and SSH host keys were regenerated on VM 112 only.
- The cloned disk's previous netplan named `ens18` for `192.168.120.103` and a different MAC, so it did not match this NIC. That file was replaced on VM 112. Before the change, DHCP had given this guest `192.168.120.180`.
- Hardware copied from VM 100: 2 vCPU, 2048 MB RAM, 60 GB disk on `local-lvm`.
- The application stack has not been installed on the guest. Docker is not installed on the Windows workstation, and the stack was not started there.

## 2026-11-22 — Proxmox VM list, read-only

A read-only `qm list` on `192.168.120.100` was run. No virtual machine was created, cloned, started, stopped, or changed.

- VM **100** exists. Its name is `CleanServer`. Status was `stopped`. The list showed 2048 MB memory and a 60 GB boot disk.
- VM **112** does not exist. The IDs present were 100–108, 110, and 111.
- The stated later plan is unchanged: if a clone is approved, clone VM 100 to VM 112 and use `192.168.120.112`.
- Whether `192.168.120.112` is free was not checked.

## 2026-11-22 — Project location

- The Cursor workspace is `Z:\MultiAiAgents`.
- The only pre-existing file in that workspace was `J3G_Agent_Hub_Cursor_Master_Prompt.md`.
- The Agent Hub project directory is `Z:\MultiAiAgents\j3g-agent-hub`.
- Git resolves that folder to `//DENVER/Project_HDD/MultiAiAgents/j3g-agent-hub`.
- The owner of this project states that DENVER is their network share and that they own it. The project stays on that share.
- Git still prints a dubious-ownership warning for that UNC path. Commands in this repository pass a one-shot `safe.directory` exception. Global Git settings were not changed.

## 2026-11-22 — Repository

- `git init` created a repository in `j3g-agent-hub`.
- The GitHub repository already existed, was empty, and is private: `https://github.com/thefreemannet/j3g-agent-hub.git`.
- Default branch on GitHub is `main`. The local branch was moved to `main` before the first commit so the push landed on that branch.
- Commit `d495a1a` (`Initialize the J3G Agent Hub repository.`) is an empty root commit. It was pushed and `main` tracks `origin/main`.
- This machine has no Git `user.name` or `user.email` configured. That commit was authored as the GitHub login `thefreemannet` with the account noreply address `251733178+thefreemannet@users.noreply.github.com`. Git settings were not changed.
- No application source, dependency files, or secrets have been added.
