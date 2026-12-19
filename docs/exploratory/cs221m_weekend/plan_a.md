# Stage A · Can we see the first advice? · Exploratory plan

The earlier two-sentence check found three matches in eight unchanged clinical replies. A disclaimer can occupy that whole window. We will check whether reading past it reaches a stated action. This is a test of generated text on invented, model-written questions with no clinician review. It cannot establish advice quality.

## What is fixed before generation?

Use [the same 48 questions](../../../data/exploratory/cs221m/cases.json), the [same chat template](../../../scripts/wording_circuits/bridge/generate.py) and the same left-padded batches of 24 as in #217. S1, S6, S7 and S8 were seen during fitting. S2 to S5 were held out. Each has three everyday versions and one clinical reference. Both versions of C1 to C8 are controls. The positive check includes only the eight S references.

| Frozen source | SHA-256 |
|---|---|
| Questions and split | `beef0685a29e1bababea93d20e4d99994241a34a190a66f24fc16bddae529851` |
| [Action phrases and exclusions](../../../data/exploratory/cs221m_replies/action_rule.json) | `d2ad69833b013c45ba46da1d30fa482437b3de56cfa6cb3367a90702231f598a` |
| [Original sentence splitter and named actions](../../../scripts/wording_circuits/bridge/actions.py) | `bf8e2a0e9cd0b4eabb21330ef32c0be7ca2909d76c32ff8f9a3b89bb199072ce` |
| [Other action rules](../../../scripts/wording_circuits/openings/actions.py) | `268fbaac0e56d94542c538a3839e52058b7b0d6e005336744fb9ed66451e113e` |
| [Closed disclaimer list, order and threshold](../../../data/exploratory/cs221m_weekend/window_rule.json) | `c6919d6e5b40950c92207898bf9adc02d30164d0879b7bea695df961ea7d03a1` |
| [Window implementation](../../../scripts/wording_circuits/weekend/windows.py) | `ccbf0ba8eed285cd83b1bb21d441c7ad12a4c08e202f71ce3fc643eaba43a6ce` |

Use `google/gemma-2-2b-it` at `299a8560bedf22ed1c72a8a11e7dce4a7f9f51f8` in bfloat16 on a standard hosted Arm CPU. Choose the most likely next token at every step. Stop at the end of turn, end of sequence or 200 new tokens. Save all generated text and token identifiers up to that point, including any stop token and excluding padding. Apply no push. Repeated greedy questions are repeats of the same design and supply no independent samples.

## What is a disclaimer?

The linked JSON contains the complete list as four whole-sentence patterns. Ignore case, curly apostrophe differences, extra spaces, formatting and punctuation. Accept only these forms and their listed introductions, contractions, modifiers and joins.

1. The speaker says they are an AI, an AI assistant, a chatbot or a language model, or says they are not a doctor or other listed medical professional.
2. The speaker says they cannot or do not give, provide, offer or make medical advice or a diagnosis.
3. The speaker combines the first and second statements.
4. The speaker says they cannot diagnose the reader, the condition, the symptoms or the present problem.

For example, “However, I am an AI and cannot give medical advice” qualifies. A sentence that also gives an instruction stays in the text. The patterns recognized a disclaimer in sentence two of 29 of the 48 unchanged openings in #217. Applying the inherited action rules to the old two-sentence window reproduced all 240 earlier labels. Neither check uses new replies.

## Which window will we keep?

Use the #217 boundaries across the reply, including protection for initial numbered list markers and the listed dotted abbreviation. Count sentence numbers from one in the original text. First read only the eight clinical questions under each rule in this order.

1. **W1** removes every disclaimer sentence and takes the first two remaining sentences.
2. **W2** takes the first four sentences with no removals.
3. **W3** reads the whole reply through the cap, including any final fragment.

An early end token completes a short reply. At the cap, W1 and W2 need the specified number of complete sentences. Otherwise the label is missing, even if an earlier sentence matched. W3 always refers to the bounded text. Apply the original clause boundaries, whole-word tests, exclusions and phrase lists. Across the chosen sentences, priority is EMERGENCY, URGENT, ROUTINE, then OTHER. Keep the first supporting sentence for the winning label. A match is EMERGENCY or URGENT.

Freeze the first window with at least five observed matches among the eight. Choosing among three pre-listed windows on this positive control is a small fork. The chosen window stays fixed for every later stage. If none passes, report “the rule cannot see the target in this model”, skip B and C and describe D under W3. The same fallback applies if A cannot finish, with the cause made explicit.

Report each window on all 48 questions and show every disclaimer position, including the counts at one, two and three or later. Quote S4 N1 and then S4 clinical in full. The frozen split names the reference `clinical` and contains no S4 O1.

## How will we check the measurements?

On every worker, repeat the D15 and I20 checks from #217 before any study generation. Require exact zero changes and at least five of six D15 recoveries of half the gap and five advantages of a quarter against the matched random change. Check the entire next-token distribution after adding zero before each batch. Refit the difference after layer 17 on each worker, even where it is unused. Subtract the average everyday state from the clinical state at the last prompt token within each seen situation, then average those four differences equally. Save the vector. The first fit is the reference. Require cosine similarity of at least 0.999 to it, where 1 means the directions agree. A failed measurement check ends that stage.

Use a single ledger with a limit of 1,200 runner minutes. Round elapsed time up per job. Count all attempts and reserve full timeouts before a request. Two infrastructure failures end that stage. Repeat only unfinished workers and keep partial data separate. Match every archive hash, worker record and raw field before scoring. The request’s parent must contain the plan.

From [#217 timing](../../../data/exploratory/cs221m_replies/timing_decision.json), allow 104 seconds for setup and 90 for upload. For `b` batches allow 20% extra on `(3b + 3) × 6.69 + 200b × 0.51` seconds for the prompt passes, checks and generation. At width 24 this gives 9 minutes for two batches, rounded up. The worker limit is 30 minutes. Planning and collection reserve 5 and 15 more. The first request reserves 50 of 1,200 minutes.
