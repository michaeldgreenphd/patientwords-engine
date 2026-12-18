# Can the public dictionary keep the wording difference? · Exploratory plan 3

Use the [same split, base model, precision and term check](plan_1.md#rules-shared-by-the-three-requests) on one hosted worker after Test 2. These invented, model-written prompts have no clinician review. Apply the [exact replay rule](retry_2.md) to each batch in both steps. Discard an inexact batch and verify the entire replacement with individual passes. If D15 fails or any retained zero change alters an original probability, do not score this test.

## Which file and site

Use the last token after layer 20. This was the first layer where the previous copies reached both counts on 12/12 versions in each direction. That does not establish when the model first recorded wording.

Before planning I checked the [base model release](https://github.com/decoderesearch/SAELens/blob/fc9257bcac63c81dd55b6a5f4788970f90ec1fc8/sae_lens/pretrained_saes.yaml#L28915-L28919) and [its layer 20 catalogue](https://github.com/decoderesearch/SAELens/blob/fc9257bcac63c81dd55b6a5f4788970f90ec1fc8/sae_lens/pretrained_saes.yaml#L29252-L29266). The 16,384-entry choices average 22, 38, 71, 139 or 294 active entries. Choose the nearest to 70, breaking ties downward. The previous worker checked the public file listing without loading arrays.

- Use `google/gemma-scope-2b-pt-res` at `fd571b47c1c64851e9b1989792367b9babb4af63`.
- Use only `layer_20/width_16k/average_l0_71/params.npz` at SHA-256 `f3cee0d393bc046706c1812c5e921c92774d8641cf11f767d4716fc1b9e48b1c`.

Require a public file without credentials. Check its digest, dimensions and finite values. Reuse the earlier dictionary calculation. It maps the state to positive activations above their learned thresholds and combines the corresponding vectors and offset to rebuild the state. Use float32 and round the rebuilt state to the model’s bfloat16 before comparisons. Use float64 for squared distances.

## A. Does copying the rebuilt state carry the effect?

For each of 12 test versions, replace the everyday state by that situation’s rebuilt clinical state. Divide the rise in group probability by the original clinical minus everyday gap. In two separate copies use the next test situation’s rebuilt clinical and rebuilt everyday states, wrapping S5 to S2 and matching the version number. Divide the difference between those outputs by the same original gap. This second measure is the specific recovery in [Lesson 7](../cs221m/lesson_07_mediation.md).

Require at least 9/12 reaching 0.50 recovery and at least 9/12 reaching 0.25 specific recovery. Omit ratios below 0.05 in original gap magnitude without reducing the denominator. Check two changed copies against individual runs on the first everyday test prompt. If A misses, stop.

Separately report the [Plan E](../cs221m/DECISIONS.md#plan-e-rebuild-a-state-with-a-public-dictionary) fraction explained across all 48 prompts, the 32 case prompts and the 16 controls. It is one minus total squared reconstruction error divided by total squared distance from the group mean. A zero denominator is undefined. These descriptive values cannot change a decision.

## B. Does the difference survive?

Subtract the everyday state from its clinical reference on each pair. Repeat with both rebuilt states. Take one minus the squared distance between these two differences divided by the squared length of the original difference. Keep negative values. A zero original length cannot count as a success.

Also replace each prompt’s own state with its own reconstruction, checking the first changed output against an individual run. Require a retained share of at least 0.50 on 9/12 pairs and an absolute change in the probability gap no greater than one quarter of the original gap magnitude on 9/12 pairs. The qualifying sets may differ. If B misses, stop.

## C. Only if A and B pass, which indices repeat?

On S1, S6, S7 and S8 alone, subtract each situation’s mean everyday activation from its clinical activation. Rank the four-situation means from largest to smallest using signed values. Take five indices, starting at zero and resolving ties by lower index. Record only indices and signs. Compare the sign on S2 through S5 in version order and C1 through C8 in numerical order. A consistent entry needs the same nonzero sign as training on at least 9/12 test pairs and at most 2/8 control pairs. This describes consistency separately from dictionary fit. Do not name, interpret or alter entries.

## How much can run

Allow 72 full term passes, 48 ordinary passes, 36 unchanged final positions and 12 batches of 4 final positions for A, plus 2 full passes checking copies. If A passes, allow 16 batches of 2 positions and 1 full check for B. C reuses the states without further model passes. Allow up to 116 individual passes through the last 5 layers and up to 40 full checks if every batch needs replay. The time limit still applies. Expect 12–50 worker minutes including setup and the public file. Reserve 75 minutes for the worker, 5 for planning and 15 for collection. Do not request it with fewer than 95 minutes left.
