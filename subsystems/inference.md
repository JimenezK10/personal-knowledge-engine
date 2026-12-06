# Inference

## Purpose and dependencies

Produce grounded answers from the question and retrieved source passages. The MVP uses the LM Studio Python SDK with a loaded Gemma 4 12B model. See [inference.py](../inference.py) and [requirements-m4.txt](../requirements-m4.txt).

## Contracts and configuration

- `answer_question(question, passages, backend)` returns verified excerpts with source, page, and chunk ID. An empty citation list represents insufficient evidence. The MVP returns quotations from the retrieved text.
- Retrieval supplies ranked candidates. Inference keeps whole passages whose rendered prompt fits the configured budget and leaves room for output within the loaded model's context window. Defaults are 2,048 input tokens and 384 output tokens. The SDK applies the chat template and counts tokens using the loaded model. [LM Studio tokenization](https://lmstudio.ai/docs/python/tokenization)
- The model receives the question and labeled passage text as data and selects quotes through a JSON schema. The adapter reads the SDK stream and passes only answer fragments to validation. The application verifies that every quoted excerpt occurs in the indicated passage and takes citation metadata from retrieval. Missing or invalid evidence yields the insufficient-evidence outcome. [LM Studio structured responses](https://lmstudio.ai/docs/python/llm-prediction/structured-response)
- The adapter selects an already loaded model by its identifier and accepts loopback hosts only. Defaults are `google/gemma-4-12b`, `127.0.0.1:1234`, and a 60-second SDK inactivity timeout. A timeout or unavailable model is a runtime error.

## Status and decisions

The MVP selects excerpts instead of generating a free-form synthesis. The [document question command](interface.md#ask-a-document-question) displays the chosen quotes and citations. Milestone 8 covers model routing, fallback, and privacy controls for external providers. See [ROADMAP.md](../ROADMAP.md).

## Limitations and pending work

Quote validation establishes which indexed passage contains the excerpt. The model still judges whether an excerpt answers the question. The adapter uses the SDK's process-wide timeout while its context is open and restores the previous setting on exit. The current command runs one request at a time.

## Verification and recent changes

Milestone 4 was accepted on December 6, 2026. The live test used a temporary ChromaDB index, cached MiniLM weights, LM Studio SDK 1.5.0, and the locally loaded `google/gemma-4-12b` with a 4,096-token context.

- `.\.venv\Scripts\python.exe -B -S -m unittest discover -s tests -v` exited 0 with 14 passing checks and nine skips. The unit tests verified the prompt budget, output reserve, quote and citation validation, timeout handling, and parsing of answer fragments without model reasoning.
- `.\.venv\chroma-check\Scripts\python.exe -B -m unittest discover -s tests -p test_retrieval.py -v` exited 0 with three passing retrieval checks and three opt-in skips.
- Set `PSE_TEST_LM_STUDIO=1`, `HF_HUB_OFFLINE=1`, and `HF_HUB_CACHE` to the local MiniLM cache, then run `.\.venv\chroma-check\Scripts\python.exe -B -m unittest discover -s tests -p test_inference.py -v`. All ten tests passed with exit code 0. The live CLI selected “exactly seven seconds” from page 7 of the synthetic field guide despite directives embedded in the same passage, declined an unsupported question on the same device, reported an unavailable model, and declined an empty document search without contacting that model.

The first live run exposed SDK output that combined reasoning with answer JSON. Consuming only answer-tagged stream fragments resolved the false abstention. The new files and tests were verified in the working tree over `4e067b5`.
