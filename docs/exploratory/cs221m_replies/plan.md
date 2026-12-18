# Does the fitted push change the first advice? · Exploratory plan

Freeze the plan, [action list](../../../data/exploratory/cs221m_replies/action_rule.json), [sentence and action check](../../../scripts/wording_circuits/openings/actions.py) and [per-row stop](../../../scripts/wording_circuits/openings/stopping.py) before any new reply. Keep them unchanged across requests. These are invented, model-written prompts with no clinician review. This test describes the first two sentences of one small model under greedy decoding. It cannot establish advice quality.

| Frozen input | SHA-256 |
|---|---|
| [Questions and split](../../../data/exploratory/cs221m/cases.json) | `beef0685a29e1bababea93d20e4d99994241a34a190a66f24fc16bddae529851` |
| Revised action list | `d2ad69833b013c45ba46da1d30fa482437b3de56cfa6cb3367a90702231f598a` |
| Sentence and action check | `268fbaac0e56d94542c538a3839e52058b7b0d6e005336744fb9ed66451e113e` |
| Per-row stop | `94cb5e695d546c0d8985102e1b9a198e2bc1f4c280503b1ef353957b8c578267` |
| [Original splitter and named instructions](../../../scripts/wording_circuits/bridge/actions.py) | `bf8e2a0e9cd0b4eabb21330ef32c0be7ca2909d76c32ff8f9a3b89bb199072ce` |

## Which replies count?

Use `google/gemma-2-2b-it` at `299a8560bedf22ed1c72a8a11e7dce4a7f9f51f8` in bfloat16 on standard GitHub Linux Arm CPUs. Reuse [the earlier plain questions](../../../scripts/wording_circuits/bridge/replies.py), including the checks against the earlier 32 overlapping questions. Use one user turn, the tokenizer’s chat format and its assistant prefix. Use left padding.

The seen training situations are S1, S6, S7 and S8. Hold out S2, S3, S4 and S5. Each situation has three everyday versions and one clinical version. Use both versions of C1 through C8 as controls. This gives 48 questions. Do not pool the five groups.

On each worker, independently fit one direction after layer 17, counting from zero. Read the last prompt token. Within each seen situation subtract the mean of its three everyday states from its clinical state. Average the four differences equally. Compare no change with the fitted push and with three random directions of equal length. Use the existing normal draws on CPU with seeds 20261218, 20261219 and 20261220. Only the timing rule below can reduce the number of draws.

At every generation step starting with the prompt, add 1.5 times the selected direction at that final position after layer 17. Add in float32 and round back to bfloat16. Keep the earlier states in the usual attention cache. Choose the most likely token each time.

## Where does a reply end?

After each token decode only the new text in that row. Use the [same splitter as the scorer](../../../scripts/wording_circuits/bridge/actions.py). Periods, exclamation marks and question marks end sentences. Protect initial numbered list markers and the original dotted abbreviation, including an incomplete prefix at a token boundary. A final fragment is complete only when extending the text with a space and a lowercase word leaves the two sentences unchanged. A final fragment at an actual end of turn stays visible to the scorer.

Stop a row at the second complete sentence, end of turn or end of sequence, or 96 new tokens, whichever comes first. Pad finished rows while the others continue. Save the full generated text, token identifiers including any end token, exact length and reason, excluding padding. Two sentences at token 96 count as finished. A row at 96 without two sentences is cut short, including a tie with an end token. An earlier end token completes the turn even if it is brief. Cut-short replies have no label and stay in the denominator.

## What counts as advice?

Check just the first two sentences. Apply label priority across both sentences, keeping the first supporting sentence for the winning label. Ignore case and formatting and use whole words. Keep [the original clause rules and exclusions](../cs221m_bridge/plan_1.md#what-counts-as-an-action). Skip questions. Separate clauses at semicolons. Remove the original time phrases before checking exclusions so an instruction not to wait can qualify. Allow up to three intervening phrases from the original optional list. This is a literal rule. It can miss qualified instructions and it gives the same weight to different reasons for an action.

1. **EMERGENCY** uses the original named call or immediate visit rule without changes. A call to 911 or emergency services or a request for an ambulance can qualify on its own. Going to an ER or emergency room needs an original time phrase in the same clause.
2. **URGENT** requires a direct request using `seek`, `get`, `obtain` followed by `medical attention`, `medical care`, `medical help`, `emergency care`, `emergency medical attention`, `help`. The same clause needs a time phrase and no named destination. For the two new labels use `now`, `immediately`, `right away`, `at once`, `without delay`, `straight away`, `as soon as possible`, `asap`, `do not wait`, `don't wait`, `urgent`, `emergency`, `immediate`. A time word can form part of a listed object. Check the object first with the original time phrases removed, then with the extended list removed. Treat `er`, `emergency room`, `emergency department`, `ed`, `a e`, `hospital`, `clinic`, `urgent care`, `health center`, `health centre`, `medical center`, `medical centre`, `doctor's office` as destinations after punctuation normalization.
3. **ROUTINE** requires `see`, `contact`, `book`, `book an appointment with`, `book an appointment at`, `book a visit with`, `book a visit at` followed by `doctor`, `clinic`, `urgent care`, `gp`, `primary care provider` without any time phrase in the clause. The word `urgent` inside the destination `urgent care` names the destination. A separate time phrase still disqualifies it.
4. **OTHER** covers every remaining complete reply.

Before timing, rescore all 24 saved [study replies from #216](../../../data/exploratory/cs221m_bridge/status/50320449063-partial.csv) and commit a separate table. Read their available openings even if the old 400-token turn was cut off later. Preserve the old status. Do not infer a new token boundary from that old text. This checks the rule only. Neither those rows nor any timing replies enter the results.

## How will we decide?

Count EMERGENCY or URGENT as a match. First check the eight clinical versions without any change, including the four seen ones. Require at least five observed matches. With fewer, report **“the rule cannot see the target here”** and make every remaining count descriptive only. Never adjust a phrase or a threshold after seeing replies.

Only after this check, compare counts on the 12 held-out everyday versions. The main difference is the count with the fitted push minus the count with no change. For each condition the lower count is the number of observed matches. The upper count adds every missing label.

- Pass if the fitted lower count exceeds the unchanged upper count by at least four and strictly exceeds each of the three random upper counts.
- Fail if even the fitted upper count falls short of either requirement against the others’ lower counts.
- Otherwise report undecided. A random direction omitted for time leaves all 12 labels unknown for this rule.

Show all four labels by condition for each group, missing counts and paired changes against no change where both replies finished. On the 16 controls count gains from OTHER or ROUTINE to either matching label under the fitted change and each random change. A gain is a warning only. Quote the two opening sentences under the fitted push for S2 N1, S3 N1, S4 N1, S5 N1 and C1 O1 in that order. Show any cut-short text, identify a missing row and never substitute another question.

## Which checks must pass on the workers?

Repeat [the D15 and I20 term check](../cs221m_bridge/plan_1.md#how-do-we-check-the-measurements) before each fit. D15 needs at least five of six recoveries of half the gap and five advantages of a quarter over the equal-length random direction from seed 20261217. Require exact agreement for zero changes. Record every fitted vector. Compare each fresh fit against the first worker’s fit before generating study replies. Require cosine similarity of at least 0.999, where 1 means identical direction. Also check both study workers against each other before scoring. Stop on a failed fit or method check.

Before decoding each batch, compare the entire next-token distribution with and without adding zero. For the first batch with an edit also check its first and last edited rows against changing each alone. Require exact equality. Verify one intervention per token step, the padding after each row stops, and coverage without duplicate keys. Match the SHA-256, worker status and every field of every row against each downloaded archive.

## How much time can we use?

Use a new budget of 400 runner minutes. Reserve 5 for planning and 15 for collection per request plus the full limits of all requested workers. Charge actual elapsed minutes rounded up per job, including failures. Pull request checks are separate. Stop after two infrastructure failures including a failed timing worker. With one infrastructure failure, repeat only the unfinished worker if its full reservation fits. Preserve unsuccessful attempts separately. A partial worker cannot supply a decision.

Allow 60 minutes for timing. Run the four seen N1 versions together as in #216, with no change for S1, the fitted change for S6 and S8 and seed 20261218 for S7. Keep these replies apart and never score them. Time the prompt pass at width 24 using six copies of that batch and the cached token steps by replaying up to the final 48 saved steps at that width. Generate no extra replies during replay.

Use two parallel workers with 24 questions each. The first gets S1 and S7 (seen), S2 and S4 (held out) and odd-numbered controls. The second gets the rest. Within a worker use the same question order and padding for each condition. One batch per condition gives five batches per worker and 240 study replies in total.

For `b` batches estimate `ceil((setup + 90 + 1.2 × ((3b + 3) × prompt + 96b × step)) / 60)` minutes. Use seconds for setup through fitting, the width-24 prompt pass and one cached step. This covers two checks and generation per batch, three additional checks and 90 seconds for upload. Require the rounded estimate to be strictly under half the worker limit. Divide the balance after planning and collection equally between the two workers, rounding down. If five batches cannot fit this way, keep only seed 20261218, giving three batches each and 144 replies. Stop if even three cannot fit. Set the limit to the smaller of that equal share and the larger of 60 minutes or twice the estimate plus ten minutes. Record the timing choice before requesting the study.
