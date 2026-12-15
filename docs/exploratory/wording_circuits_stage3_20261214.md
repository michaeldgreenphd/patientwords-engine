# Do particular attention heads reproduce the change? (exploratory)

This exploratory test concerns only Gemma-2-2B in bfloat16, a reduced precision format. The
[prompts](../../data/exploratory/wording_circuits/cases.json) are model-written, not clinician-reviewed.
A frame is one sentence wording used for both sides of a comparison. A token is a word or part of one.
The outcome is the next token at a care choice. It cannot establish the safety of an answer.

The CSV covers 0 cases and 0 rewordings in total.
There were no measured gaps to drop.

This stage has no measurements. No effect can be estimated.
An attention head is a model component that reads information from other positions.

## Deviations and coverage

The [layer tests](wording_circuits_stage2_20261214.md) found no eligible case. The fixed rule therefore stopped the head search before any model call. No head removal, random control, path test or fresh rewording ran. This is an untested stage. The CSV contains only its header.

The [source CSV](../../data/exploratory/wording_circuits/stage3.csv) has SHA-256 checksum `8d51950867d2246fd1ff49e0ef41aab0bd36e5875c1d3fc864213f2f87a36b20`.
The offline check regenerates this report from the recorded measurements.
