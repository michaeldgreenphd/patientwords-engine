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
