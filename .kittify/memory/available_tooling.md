# Available Tooling

> Session record required by directive DIRECTIVE_028 (Efficient Local Tooling).
> Chosen local tools, missing-tool decisions, and remediation notes.

## Session: 2026-11-29 — mission `ontology-workbench-01M8K940` (planning phases: specify / plan / research)

| Operation | Chosen tool | Available | Notes |
|-----------|-------------|-----------|-------|
| Repository search (content) | `rg` (ripgrep) | yes (`~/.kimi-code/bin/rg`) | Used for every code search; no `grep -r` fallback needed |
| File lookup by name | `fd` | yes (`~/.kimi-code/bin/fd`) | Used for template and asset discovery (`-uu` for ignored paths) |
| Structured output filtering | `jq` | yes | Used to reduce `spec-kitty --json` output to needed fields |
| Python environment | `uv` + repo `.venv` (Python 3.13.3) | yes | Probes run with `.venv/bin/python`; scratch scripts kept outside the repo |
| Node / npm | Node 20 line, npm | yes | Only `npm view` was run (version check); nothing installed |

## Decisions

- Prefer `rg`/`fd` over recursive `grep`/`find`; prefer `jq` filters over printing whole JSON payloads.
- Read long spec-kitty prompts and reference docs by section (`sed -n 'a,bp'`), not whole-file.

## Remediation / follow-ups

- `.kittify` is on project schema 3.2.5 while the CLI is 3.2.7. `mission_type_activations` was seeded by hand so missions can be created. A full `spec-kitty upgrade` is still pending for the project owner (it triggers 10+ migrations, including git merge drivers and runtime-state cutover for existing missions).
- `spec-kitty mission show <type>` reports no registered mission types although `spec-kitty mission list` shows four built-ins; `specify --mission-type software-dev` works.
- `CLAUDE.md` states the repo has no `uv.lock`; one exists since the 2026-11-16 upstream merge and CI runs `uv lock --check`.
