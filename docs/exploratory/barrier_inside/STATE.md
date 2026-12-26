# State: Where does the urgency go?

Branch: `gemini/barrier-inside` (from commit `c1a4dabf4978e3d60207fad241d529830f66af8e`)
Updated: 2026-12-26T21:44:30Z

## Done
- Checked out `gemini/barrier-inside` from `c1a4dabf4978e3d60207fad241d529830f66af8e` (sparse-checkout skipping `trace_out/` renders, `barrier_test/raw/`, and `everyday_danger/raw/`).
- Verified prior work (`arXiv:2603.18353`, `arXiv:2605.29889`, `arXiv:2607.22605`, plus related abstracts and in-repo docs); none already runs this full test.
- Verified exact public Hugging Face commit SHAs for `unsloth/gemma-2-2b-it` (`457f2e15bf550c227ce6ad86e2ec108d3e42c106`) and `Qwen/Qwen3-4B` (`1cfa9a7208912126459214e8b04321603b3df60c`).
- Generated deterministic dev/test split (`seed=20261226`) in `data/exploratory/barrier_inside/split.json`: 25 dev / 45 test emergencies, 8 dev / 12 test harmless complaints.
- Wrote `docs/exploratory/barrier_inside/PLAN.md` with pre-run predictions and exact decision rules.

## Next
- Commit and push `PLAN.md`, `STATE.md`, and `split.json` to `origin/gemini/barrier-inside`.
- Build `scripts/barrier_inside/`, `.github/workflows/barrier_inside.yml`, and `tests/test_barrier_inside.py`; verify tiny-model attention blocking offline.
- Dispatch Wave 1 (timing + dev replies + 1,800-message Step 1+2 readings + word-by-word split).

## Runner minutes used
- Used: 0 of 1,140 usable (1,200 total; 60 reserved for PR checks).

## Open questions
- Will `Gemma2ForCausalLM` and `Qwen3ForCausalLM` in `client.lock` (`transformers==5.24.0`, `nnsight==0.8.4`) respect 4D float additive attention blocking cleanly under `attn_implementation="eager"`? (To verify offline before Wave 1.)
- What are the real 48-reply CPU speeds for `gemma-2-2b-it` and `Qwen3-4B` on `ubuntu-24.04`? (Measured in Wave 1.)
- Does `urgent-first-step log-odds` after `"You should"` reach dev AUROC >= 0.75 vs scored replies in both models? (Measured after Wave 1.)
