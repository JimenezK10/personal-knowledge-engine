# Agent workflow

- The lead engineer owns scope, milestone priorities, and significant architectural decisions.
- Local implementation agents handle bounded tasks in the assigned subsystem. Use Bionic for routine coding, VS Code for inspection, and Git for checkpoints as established in the roadmap.
- Escalate complex debugging to the designated debugging model with reproduction steps, observed and expected behavior, and evidence gathered so far.
- The senior reviewer defines task acceptance, reviews code and test evidence, and validates proposed documentation and milestone updates.

Before editing, read [PROJECT_STATE.md](PROJECT_STATE.md), the assigned subsystem document, and the relevant [roadmap](ROADMAP.md) milestone. Consult [ARCHITECTURE.md](ARCHITECTURE.md) and neighboring subsystem documents when changing a shared contract. Keep work within the task scope and consult the lead engineer before significant architectural changes. Preserve original documents and raw extraction. Keep private source material, credentials, and local environments out of commits.

Put required regression assertions in the designated test file and run that file through its normal entry point. Use shell commands to launch the test runner. If a test fails, fix the code or test fixture and rerun the same entry point. Report the command and exit code so the reviewer can reproduce the result.

After each implementation task, propose a patch for the affected subsystem document. Include contract or configuration changes, verification commands and outcomes, unresolved issues, recent changes, and the commit verified when available. Identify evidence from working-tree or untracked files. The reviewer checks the proposed update against the actual code and test evidence before accepting it. Record cross-subsystem decisions in architecture, current status in project state, and milestone acceptance or requirement changes in the roadmap.
