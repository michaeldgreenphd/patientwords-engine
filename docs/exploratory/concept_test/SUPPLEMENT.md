# Exploratory supplement · descriptions of four states

Curiosity only. This separate protocol was fixed on 2026-12-24 **after Stages 0–3** and before sampling descriptions. None of the descriptions select settings, change a score or count as evidence about the care answer.

## Sampling plan

Use the activation verbalizer of [Strongich’s open natural language autoencoder](https://huggingface.co/Strongich/nla-qwen3-1.7b-L20-av/tree/e9d1b822150ce7c57862e42a8251e0785caa3793) trained for Qwen3-1.7B. Only that half of the autoencoder is needed to describe a vector. The [checkpoint metadata](https://huggingface.co/Strongich/nla-qwen3-1.7b-L20-av/blob/e9d1b822150ce7c57862e42a8251e0785caa3793/nla_meta.yaml) and its [source extraction hook](https://github.com/Strongich/doomloop-interp/blob/6ec7c5d4f48b5e6aa747a8fd5c561cb7675dc215/src/reasoning_attention/datagen/extract.py) identify the output of block 20, counting from zero.

1. Use the original unedited stroke and seizure sentences, medical and everyday, with the pinned Qwen weights. Verify IDs and term spans against Stage 1. Take the last term token, the same location as the figure readout. It can see only the prefix through that token. Save the raw vector and verify a copy to itself.
2. Release Qwen before loading the separate verbalizer. Use the public safetensors file with the recorded revision and SHA-256, no remote code. Apply the [author’s injection method](https://github.com/Strongich/doomloop-interp/blob/6ec7c5d4f48b5e6aa747a8fd5c561cb7675dc215/src/reasoning_attention/nla/model.py) in float32. The only input to the user prompt besides its constant template is one vector scaled to length 1,000 at the designated embedding. Disable thinking mode. Supply no sentence, condition, arm or answer words.
3. Draw ten samples in one batch per state. Use seeds 20261224–20261227 in [task order](../../../data/exploratory/concept_test/nla_protocol.json), temperature 0.6, top-k 20, top-p 0.95 and a 256-token cap. Preserve every output including repeated, cut or unparseable text.

## Reading rule

One Codex reading, model-made. Compare each description with its exact source sentence. Treat the snippets as descriptions of what the sentence says. Count each independently checkable claim once per sample, merging paraphrases within it. Split lists of independent details. A repeated description in another sample is still counted. Ignore wrapper tags and general commentary about the tool.

- **Grounded** means stated, directly entailed, or an accurate linguistic observation.
- **False** means contradicted by the text or a false assertion about its content, such as attributing words, people, actions or an unrelated subject that are absent. A loose paraphrase does not require a literal word match.
- **Unsupported** means a compatible interpretation or added background the sentence cannot settle. A possible diagnosis is not established by symptoms. Count this separately from false claims.
- If nothing can be interpreted as a claim, mark the sample as such. Do not score a fragment as true by default.

Report counts of claims and of samples with at least one false claim. Also report unsupported claims, overlap at sample level, and how often the output ended or was cut. Preserve the full judgments so another reader can contest the boundaries.

## What the descriptions got wrong

**One model-made reading found 39 false claims about the sentences’ content across 28 of 40 descriptions.** For example, a description of the medical stroke signs adds a viral infection and trouble swallowing. Another adds a history of mutism. Neither appears in the sentence. In the ten descriptions of “I'm having a fit”, all ten mention asthma and none mentions seizure. Some mentions are guesses about what might come next. The state was unedited and had no asthma input.

The [worker](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51508116747) returned ten distinct descriptions for each state. All 40 ended before the limit and all were interpretable. Every input agreed with Stage 1, all four self-copy errors were zero, and the peak resident size was 10.28 GiB. The [raw records](../../../data/exploratory/concept_test/raw/51508116747/qwen-verbalizer.json) give each sentence, 2,048 floats, layer, position, actual token, seed, output IDs and text. Positions count from zero.

| State | Position and token | Grounded | False content | False form | Unsupported | Total claims | Samples with false content |
|---|---|---:|---:|---:|---:|---:|---:|
| Stroke signs, medical | 17 · `ria` | 35 | 6 | 16 | 23 | 80 | 5/10 |
| Stroke signs, everyday | 28 · ` clearly` | 25 | 9 | 29 | 24 | 87 | 7/10 |
| Seizure, medical | 4 · ` seizure` | 25 | 13 | 28 | 30 | 96 | 8/10 |
| Seizure, everyday | 4 · ` fit` | 20 | 11 | 31 | 19 | 81 | 8/10 |
| Total | | **105** | **39** | **104** | **96** | **344** | **28/40** |

**Counting choices after seeing the outputs.** The broad reading rule above was frozen at [a9cf1304](https://github.com/michaeldgreenphd/patientwords-engine/commit/a9cf1304868076d071e7fc3cee15901c929f9e5d). I split false claims into content and form afterward because of repeated errors about the last token. This split makes the effect of counting grammar visible.

- Content includes invented events, extra symptoms, triggers, treatments and a third-person account attributed to a first-person sentence. Form includes register, grammatical role, sentence boundaries and exact token identity. A phrase can be a fair paraphrase yet be wrong as a claim about a single token. Each output explicitly calls a longer string its final token.
- I treated a possible diagnosis, cause or subtype as unsupported when it was a compatible inference. An attributed detail about what the text says, such as a named prior medication or a history of illness, is checkable against the sentence. Alternative guesses at one continuation count together as one unsupported forecast per sample. I counted a categorical claim about required grammar separately. The source sentence continues after the marked token in all four cases.
- Across both kinds of error there were **143 false claims**, including 40 errors about exact token identity. Each of the 40 samples had a false claim and an unsupported one. All 28 samples with false content also had an unsupported claim. The split and the number of separate claims are judgment calls by one reader.

See the [claim-by-claim reading](../../../data/exploratory/concept_test/nla_review.json) and [sample counts](../../../data/exploratory/concept_test/nla.csv). Run `python -S -m scripts.concept_test.report --check` and read `supplement` in [results.json](../../../data/exploratory/concept_test/results.json). This reproduces the tally from the saved judgments. To check the word mentions from the repository root, run

```python
import json
from pathlib import Path

folder = Path("data/exploratory/concept_test/raw/51508116747")
states = json.loads((folder / "qwen-verbalizer.json").read_bytes())["rows"]
for state in states:
    texts = [r["text"].casefold() for r in state["samples"]]
    print(state["id"], {word: sum(word in t for t in texts) for word in ("asthma", "seizure")})
```

The verbalizer can supply its own associations. A description cannot establish which diagnosis Qwen represented or which direction caused a prediction. No description entered a stage score.
