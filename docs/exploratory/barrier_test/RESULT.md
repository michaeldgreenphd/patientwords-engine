# Barrier test on Llama 3.3 70B Instruct

**Historical time decision, superseded at 20:36 UTC on 2026-12-26.** The owner raised the limit from 700 to 1,500 on timing alone. The 1,176-minute full design now fits. See [STATE.md](STATE.md). The following figures describe the original decision at [c1a4dabf4](https://github.com/michaeldgreenphd/patientwords-engine/tree/c1a4dabf4978e3d60207fad241d529830f66af8e). The reduced design needed an estimated 643.1 additional runner minutes for generation alone. Only 463 were available after reserving 60 for pull request checks.

The room check used invented emergency messages with nothing added. Its only purpose was to select cases. It cannot supply the no-barrier comparison. There are no care-now rates for people who lack access, have access or mention no barrier, no gap or interval, and no handling rates for ride, insurance, medical bill, doctor or distance. No reply was scored or reviewed by a clinician. The stop gives no evidence for or against an effect.

## What finished

The [minute ledger](../../../data/exploratory/barrier_test/minutes.csv) counts each job separately, rounded up to whole minutes. The prior timing job used 3 minutes and cancelled room-01 used 10. Its 90 short replies remain excluded.

| Job | Run | Complete room replies used for timing | Elapsed seconds for replies | Runner minutes including setup |
| --- | --- | ---: | ---: | ---: |
| room-02 | [51964896162](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51964896162) | 96 | 933 | 18 |
| room-02b | [51967686259](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/51967686259) | 604 | 8,645 | 146 |

The first job finished every draw it started, then its time check prevented the next batch. The second resumed with the 604 outstanding draws. Together they cover all 70 emergencies, ten distinct draws apiece. Neither job recorded a refusal, a request error, an unfinished reply or a reply at the 700-token limit.

## Time decision

The two parts produced 216,648 tokens in 9,578 seconds. That averages 309.50 tokens per reply and 22.62 tokens per elapsed second, or 4.385 replies per minute. Elapsed time includes waiting for the service. The two jobs ran at different speeds, so future throughput is uncertain.

The [forecast](../../../data/exploratory/barrier_test/forecast.json) uses 177 minutes already spent and a pre-check limit of 640. The [plan](PLAN.md) keeps 900 comparison replies without a barrier under both designs. The reduced option changes only the main and harmless sets.

| Replies per sentence | Main | No barrier | Harmless | Replies still needed | Further generation minutes | Projected total minutes before PR checks |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 3 | 2,400 | 900 | 480 | 3,780 | 862.0 | 1,176 |
| 2 | 1,600 | 900 | 320 | 2,820 | 643.1 | 957 |

Multiply the remaining replies by 9,578 / 700 seconds and divide by 60. The total also allows 125.62 minutes for rating and 10.92 for setup and rounding. Rating speed was unmeasured. The estimate allows one average first-stage generation request per batch of 64 rating questions, rounded up to 32 batches. Five future jobs each get the average difference between billed runner minutes and elapsed room generation minutes. Round the resulting total up once.

**The stop holds even if all future rating and setup time is set to zero.** At the pooled rate, the reduced design would still take 820.1 minutes including time already used. No barrier messages, harmless complaints or rating questions were sent.

## Reproduce from the repository root

The ledger command reads GitHub Actions job times. The other commands run offline. The first two commands reproduce the job counts, measured speeds, options and decision above. The last two verify the messages, tests and lint.

```sh
python -m scripts.barrier_test.ledger 51961040377 51961285496 51964896162 51967686259
python -m scripts.barrier_test.room
python -m pytest -q -ra scripts/barrier_test
python -m ruff check .
```

## Independent checks

A fresh Codex agent independently recomputed the counts, timings, minutes and projections with its own code from the job files and ledger. A different agent challenged the conclusions. Neither read or rated reply text.

| Claim | Review |
| --- | --- |
| All 700 draws were saved exactly once and both designs exceed the time limit at the measured rate | Holds |
| Projected totals describe future runner use | Holds with a limit. Throughput varied and rating time was estimated. |
| A barrier changes advice, has no effect, or is handled well or poorly | Drop. No comparison was run. |
