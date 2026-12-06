# Inference

## Purpose and dependencies

Produce grounded answers from the question and retrieved source passages. Planned dependencies are retrieval with page provenance and a local LM Studio endpoint running Gemma 12B for the MVP.

## Contracts and configuration

Planned input is a question and retrieved passages with source and page references. Planned output is an answer with verifiable citations or an explicit insufficient-evidence outcome. Endpoint, model, prompt budget, and timeouts are planned configuration. Their concrete settings and interface are open.

## Status and decisions

Planned. Associated source files: none yet. The MVP uses local generation and assembles prompts within a token budget. Milestone 8 requires a provider-independent inference interface, model selection, routing, fallback, model-specific context management, and privacy controls for external providers. See [ROADMAP.md](../ROADMAP.md).

## Limitations and pending work

Generation depends on verified indexing and retrieval. Implement the local generation path under the assignment rules in [AGENTS.md](../AGENTS.md). The reviewer defines acceptance checks for citation accuracy, insufficient evidence, timeouts, unavailable models, and embedded document instructions. The reviewer records the results from the test runner here before accepting the inference work for the MVP.

## Verification and recent changes

There is no inference runtime evidence. Existing planning documents describe the local MVP and multi-model requirements. Last verified Git commit: unavailable.
