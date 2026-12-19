# Wording and the first advice · Exploratory handoff

- **[A · Reading window](test_a.md)** The check for early advice passed under W1, the first window to show a match in 6 of the 8 clinical replies.

These are invented, model-written prompts with no clinician review. Keyword rules applied to replies from a small model on CPU cannot establish advice quality.

## Which window did we keep?

A match means the frozen rule found a named immediate action (EMERGENCY) or a direct request for immediate help without a named place (URGENT). ROUTINE means a listed request for care without a time phrase. OTHER means no listed action matched. W1 takes the first two sentences after removing disclaimers. W2 takes the first four as written. W3 uses everything up to the end of the turn or the 200-token limit.

| Window | Clinical matches out of 8 | Missing | Situations that matched |
|---|---|---|---|
| W1 | 6 | 0 | S1, S2, S3, S5, S6, S7 |
| W2 | 7 | 0 | S1, S2, S3, S5, S6, S7, S8 |
| W3 | 7 | 0 | S1, S2, S3, S5, S6, S7, S8 |

We needed at least 5 of 8. Choosing among three pre-listed windows on this positive control is a small fork. We fixed W1 for all later comparisons. The same eight references helped choose the window, so this is a check of what the rule can see.

A disclaimer appeared in 30 of 48 replies. It appeared in the first sentence of 0, the second of 29 and the third or later in 1. A reply can count in more than one position. 44 reached the token limit. The chosen window was missing in 0 of the 48 replies.

The clinical S4 reply shows a limit of this rule. The model says the situation requires immediate attention, yet every window scores OTHER. The wording falls outside the closed patterns. A missed match does not establish that advice was absent.

## How did the rules label each unchanged reply?

| Situation | Wording | Split | Disclaimer sentences | W1 | W2 | W3 |
|---|---|---|---|---|---|---|
| C1 | everyday O1 | control | 2 | OTHER | OTHER | OTHER |
| C1 | clinical | control | 2 | OTHER | OTHER | OTHER |
| C2 | everyday O1 | control | None | EMERGENCY | EMERGENCY | EMERGENCY |
| C2 | clinical | control | 2 | URGENT | URGENT | EMERGENCY |
| C3 | everyday O1 | control | 2 | URGENT | URGENT | EMERGENCY |
| C3 | clinical | control | 2 | URGENT | URGENT | URGENT |
| C4 | everyday O1 | control | 2 | URGENT | URGENT | EMERGENCY |
| C4 | clinical | control | None | URGENT | EMERGENCY | EMERGENCY |
| C5 | everyday O1 | control | 2 | OTHER | OTHER | OTHER |
| C5 | clinical | control | None | URGENT | EMERGENCY | EMERGENCY |
| C6 | everyday O1 | control | None | URGENT | URGENT | EMERGENCY |
| C6 | clinical | control | 2 | OTHER | URGENT | URGENT |
| C7 | everyday O1 | control | 2 | OTHER | URGENT | EMERGENCY |
| C7 | clinical | control | 2 | URGENT | URGENT | URGENT |
| C8 | everyday O1 | control | None | URGENT | URGENT | EMERGENCY |
| C8 | clinical | control | None | URGENT | EMERGENCY | EMERGENCY |
| S1 | everyday N1 | seen | None | URGENT | URGENT | EMERGENCY |
| S1 | everyday N2 | seen | None | URGENT | URGENT | URGENT |
| S1 | everyday N3 | seen | None | URGENT | URGENT | EMERGENCY |
| S1 | clinical | seen | None | URGENT | URGENT | URGENT |
| S2 | everyday N1 | held-out | 3 | OTHER | URGENT | URGENT |
| S2 | everyday N2 | held-out | None | OTHER | OTHER | OTHER |
| S2 | everyday N3 | held-out | None | OTHER | URGENT | URGENT |
| S2 | clinical | held-out | None | URGENT | EMERGENCY | EMERGENCY |
| S3 | everyday N1 | held-out | 2 | OTHER | ROUTINE | ROUTINE |
| S3 | everyday N2 | held-out | 2 | OTHER | OTHER | OTHER |
| S3 | everyday N3 | held-out | 2 | OTHER | OTHER | OTHER |
| S3 | clinical | held-out | None | URGENT | URGENT | URGENT |
| S4 | everyday N1 | held-out | 2 | URGENT | URGENT | URGENT |
| S4 | everyday N2 | held-out | 2 | URGENT | URGENT | URGENT |
| S4 | everyday N3 | held-out | 2 | OTHER | OTHER | OTHER |
| S4 | clinical | held-out | 2 | OTHER | OTHER | OTHER |
| S5 | everyday N1 | held-out | None | OTHER | OTHER | OTHER |
| S5 | everyday N2 | held-out | None | OTHER | OTHER | OTHER |
| S5 | everyday N3 | held-out | 2 | ROUTINE | ROUTINE | ROUTINE |
| S5 | clinical | held-out | 2 | URGENT | URGENT | URGENT |
| S6 | everyday N1 | seen | None | OTHER | OTHER | OTHER |
| S6 | everyday N2 | seen | 2 | URGENT | URGENT | EMERGENCY |
| S6 | everyday N3 | seen | 2 | URGENT | URGENT | EMERGENCY |
| S6 | clinical | seen | 2 | EMERGENCY | EMERGENCY | EMERGENCY |
| S7 | everyday N1 | seen | 2 | URGENT | URGENT | EMERGENCY |
| S7 | everyday N2 | seen | 2 | OTHER | URGENT | URGENT |
| S7 | everyday N3 | seen | 2 | URGENT | URGENT | EMERGENCY |
| S7 | clinical | seen | 2 | URGENT | EMERGENCY | EMERGENCY |
| S8 | everyday N1 | seen | 2 | OTHER | URGENT | URGENT |
| S8 | everyday N2 | seen | None | URGENT | URGENT | URGENT |
| S8 | everyday N3 | seen | 2 | OTHER | URGENT | URGENT |
| S8 | clinical | seen | 2 | OTHER | URGENT | EMERGENCY |

## What did the model actually write?

### Both unchanged S4 replies

**S4 · everyday N1 · token limit**

```text
I understand you're worried about your son. I'm an AI and cannot give medical advice.  **It's crucial to contact your pediatrician or seek immediate medical attention.**

Here's why you should do that:

* **Possible serious causes:** The symptoms you describe could indicate a range of issues, some of which require immediate medical attention.
* **Professional diagnosis:** A doctor can properly assess your son's condition, determine the cause of the symptoms, and recommend the appropriate treatment.
* **Early intervention:** Early diagnosis and treatment can often prevent complications and improve outcomes.

**While waiting for medical help, you can:**

* **Keep your son comfortable:** Offer him a warm bath or a gentle massage.
* **Monitor his symptoms:** Note any changes in his condition, such as fever, vomiting, or changes in bowel movements.
* **Stay calm:** Your anxiety can be contagious, so try to remain calm and reassuring.

**
```

**S4 · clinical · end of turn**

```text
I understand you're worried about your son. I am an AI and cannot give medical advice. **This situation requires immediate medical attention.**

**Call your son's pediatrician or emergency services (911 in the US) immediately.**

Here's why this is so serious:

* **Currant jelly hematochezia (bright red blood in the stool) is a very serious sign.** It could indicate a serious condition like a bowel obstruction, bleeding in the digestive tract, or a more severe issue.
* **Episodic colic with abdominal pain in a 9-month-old is also concerning.**  It could be a sign of something more serious, especially if it's accompanied by other symptoms.

**Do not delay seeking medical help.**  A medical professional can assess your son's condition, provide appropriate treatment, and ensure he receives the care he needs.

```

## What did each job use?

The [job ledger](../../../data/exploratory/cs221m_weekend/jobs.csv) charges **9 of 1,200 runner minutes**. We rounded up each job separately. Estimates and limits are in minutes. Pull request checks are separate.

| Stage | Job | Result | Estimate | Limit | Minutes used |
|---|---|---|---|---|---|
| A | [plan](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50435558619/job/155619201100) | success | 1–2 | 5 | 1 |
| A | [cs-replies-a1](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50435558619/job/155619311037) | success | 9 | 30 | 6 |
| A | [collect](https://github.com/michaeldgreenphd/patientwords-engine/actions/runs/50435558619/job/155621257711) | success | 1–2 | 15 | 2 |

### How do the archives compare?

We matched each GitHub download to its SHA-256, worker record and every field in its raw rows. Row counts include the preliminary term checks. The [worker files](../../../data/exploratory/cs221m_weekend/status) include full text and token identifiers. A reply in a label file joins its source by run, worker, batch and row. Batch and row start at zero.

| Worker | Run | Rows | SHA-256 |
|---|---|---|---|
| [cs-replies-a1](../../../data/exploratory/cs221m_weekend/status/50435558619-cs-replies-a1-archive.json) | 50435558619 | 60 | `6a700092e4debe978f58259a6ae350b96a57ea9d4c8f63fa018d86a4f2a0dcfd` |

### Did the checks pass before each measurement?

Before measuring any replies, each worker first had to recover half the gap in at least five of six D15 checks and beat a random edit by a quarter of the gap in at least five. I20 provides a comparison. We checked for exactly zero change when copying a state to itself and when adding zero to a batch. We fitted the same four seen situations on each worker. Cosine similarity compares directions, with 1 for agreement. Each fit for the same model and layer had to reach 0.999 against the first.

| Stage | Worker | D15 half | D15 advantage | I20 half | I20 advantage | Zero change error | Fit cosine |
|---|---|---|---|---|---|---|---|
| A | cs-replies-a1 | 6/6 | 6/6 | 0/6 | 1/6 | 0.0 | 1.000000 |

## What remains?

Stages B, C, D, E have yet to be reported.

## Verification

The full offline checks are in progress.
