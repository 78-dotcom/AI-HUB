# VPN lab (experimental)

This directory is isolated from the AI-HUB application. It contains reproducible
capability checks and, later, narrowly scoped experiments for the adaptive VPN
design. No VPN implementation or cryptographic protocol is being selected here.

## E0 — runner capability probe

The manually triggered workflow `.github/workflows/vpn-lab-e0.yml` runs on a
fresh GitHub-hosted Ubuntu runner and checks:

- root privileges and basic runner metadata;
- `/dev/net/tun` and creation/deletion of a temporary TUN interface;
- creation/deletion of a temporary network namespace;
- creation/deletion of a temporary veth pair;
- adding/removing `tc netem` on that temporary veth (not on the runner's
  primary interface);
- read-only visibility of the nftables ruleset.

The probe attempts cleanup even after a failed check. It makes no changes to
external servers, repository services, firewall rules, or user devices.

## Interpretation

- `PASS`: the specific capability worked on this runner.
- `BLOCKED`: at least one required capability did not work.
- `WARN`: optional diagnostic unavailable (for example, nftables listing).

E0 does **not** prove TUN data-plane correctness, DPI resistance, TCP session
continuity, Android/iOS behavior, or long-run stability. It only decides whether
this ephemeral runner is suitable for the next isolated Linux experiments.

The report is uploaded as a GitHub Actions artifact named `vpn-lab-e0-report`.
