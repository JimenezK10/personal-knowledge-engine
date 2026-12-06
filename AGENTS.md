# Agent workflow

The lead engineer owns scope, milestone priorities, and significant architectural decisions. Consult the lead engineer before changing any of them.

## Reviewer

The reviewer plans work, prepares context, defines acceptance criteria, and owns test design, including writing and maintaining regression and acceptance tests. The reviewer inspects code, evaluates verification evidence, decides task acceptance and completion, and updates subsystem documentation.

Before issuing an implementation task, read [PROJECT_STATE.md](PROJECT_STATE.md), the assigned subsystem document, and the relevant [roadmap](ROADMAP.md) milestone. Consult [ARCHITECTURE.md](ARCHITECTURE.md) and neighboring subsystem documents for shared contracts. Give the implementer a bounded objective, the exact source files authorized for editing, the relevant documentation and source files to read, and any explicitly authorized interface changes. Use Bionic for routine implementation, VS Code for inspection, and Git for checkpoints as established in the roadmap.

After reviewing the code and test evidence, update the affected subsystem document with contract or configuration changes, verification commands and outcomes, unresolved issues, recent changes, and the verified commit when available. Identify evidence from working-tree or untracked files. Record cross-subsystem decisions in architecture, current status in project state, and milestone acceptance or requirement changes in the roadmap.

## Local implementers

- Read the relevant subsystem documentation and source files before editing.
- Implement the assigned requirements in the explicitly authorized source files only. Preserve existing interfaces unless the assignment explicitly authorizes a change. Refer any needed scope or file changes to the reviewer.
- Keep troubleshooting bounded. Report complex failures to the reviewer for escalation.
- Return the files changed, a summary of modifications, and any implementation limitations or unresolved issues to the reviewer for inspection.

Local assignments are limited to source implementation. Test design and edits, formal verification, completion decisions, and subsystem state documentation are the reviewer's responsibility.

## Test execution and debugging

Conventional test runners and scripts execute tests and collect verification evidence. The reviewer puts required regression assertions in the designated test file and launches its normal entry point from the shell. Record the command, exit code, and relevant output. After a correction, rerun the same entry point.

The reviewer routes complex failures to an independent debugging agent with reproduction steps, expected and observed behavior, and the evidence collected so far. The debugging agent returns its findings to the reviewer, who scopes any implementation follow-up.

Preserve original documents and raw extraction. Keep private source material, credentials, and local environments out of commits.
