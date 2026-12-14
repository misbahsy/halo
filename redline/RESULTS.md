# Redline | Findings, December 13

We have trained adapters. We do **not** have a human-validated win over the other systems. The blind HTML panel is a way to collect votes; generating it produces none.

The clearest practical result on the documentation examples is also a counterexample to a popular metric. On a fictional command-line setting, Nemotron reduced a 70-word explanation to 19 words and dropped the 30-second default. Choice03 retained the default in 31 words, but ended with a redundant sentence. No AI Slop used the same 31 words without that closing sentence. Inspect all six examples in the results book. These are not a hidden test.

## Public writing comparisons

Values are combined judge wins / ties / losses for the named candidate. The first two runs were planned before scoring; subsequent runs are exploratory. See PROTOCOL.md for policies and prompts. One generation per system; archived systems have unknown budgets. The human panel at [Slashy](https://labs.slashy.com/prose-test.json) rated five earlier systems, never Redline. Of 300 pairs, our combined automated judgment matched the panel 73 times, disagreed 158 times and tied 69 times. Treat every column below as a machine comparison.

|Opponent|voice03|choice03|clean04|align05|pressbase|press06|againbase|againchoice03|againnews07|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|prose|5/5/20|9/4/17|6/9/15|6/7/17|10/4/16|2/5/23|12/2/16|12/2/16|1/3/26|
|claude-opus-5.5|0/0/30|0/2/28|0/1/29|0/1/29|0/1/29|0/0/30|0/0/30|0/1/29|0/0/30|
|gpt-6.2-astra|0/0/30|0/3/27|0/1/29|1/1/28|0/3/27|0/0/30|0/2/28|0/0/30|0/0/30|
|qwen3.8-27b|1/1/28|3/3/24|2/2/26|2/2/26|2/4/24|0/0/30|1/0/29|1/1/28|0/0/30|
|gemini-4-neon|0/1/29|1/1/28|1/1/28|0/2/28|0/0/30|0/0/30|0/0/30|0/0/30|0/0/30|
|base|0/2/28|1/6/23|1/6/23|3/3/24|3/7/20|0/2/28|3/7/20|4/4/22|0/1/29|
|baseno-ai-slop|6/14/10|14/8/8|15/6/9|14/9/7|13/11/6|2/17/11|16/11/3|20/6/4|2/13/15|
|basestop-slop|8/10/12|18/4/8|17/5/8|15/6/9|18/9/3|4/15/11|22/5/3|21/5/4|4/11/15|
|cadence|6/7/17|15/5/10|14/6/10|11/6/13|16/5/9|4/9/17|18/8/4|23/1/6|4/7/19|
|nemo|0/4/26|8/7/15|5/5/20|4/5/21|4/6/20|0/2/28|2/4/24|3/6/21|1/0/29|

The social tasks compare against 71 archived tweet responses and 59 archived video-script responses, not reruns of the authors' custom weights. Selection and token budgets can differ.

|Opponent|voice03|choice03|clean04|
|---|---:|---:|---:|
|tweet-v5|42/11/18|54/7/10|53/6/12|
|ugc-first|45/6/8|57/0/2|51/4/4|
|ugc-picked|45/4/10|55/2/2|48/4/7|
|claude-social|0/2/57|1/2/56|2/1/56|

## Reliability and scope

- Among 226 non-tied machine comparisons with unequal word counts, machines preferred the longer answer 145 times; humans did 83 times. The descriptive 95% interval for this 27.4-point gap is [13.8, 39.8] resampling all ten comparisons as a cluster per prompt, excluding ties from the statistic. Without comparisons involving Prose it shrinks to 13.2 points [−2.0, 27.7]. The model identities and style are confounders. See length.py.
- One run per method. Changed versions are exploratory. No human win claim, no search or detector claim. We can date the sources, not certify who wrote them or what the pretrained models have already seen.
- The ASSET corpus (Alva-Manchego et al., ACL 2020, CC BY-NC 4.0) was used for evaluation only. Each row has ten human simplifications. The metric rewards overlap on phrases added, kept and deleted. These scores concern sentence simplification, not human preference.
- Of 68 reconstructed drafts in the cleaned run, ten differed in the presence of first-person language, including both harmless inclusive phrasing and a missed narrator change. We excluded those from the independent shorthand pool. Automated checks cannot certify fidelity.
- Timeline: voice03 (174 rows, supervised), choice03 (126 edits, preference plus supervised), clean04 (116 rows, supervised), align05 (same 116, effort matched), press06 (135, with 19 archived government rewrites and an editorial brief), news07 (321 shorthand-to-prose pairs). Counts are before the internal validation split. For the latter experiment base Inkling takes notes, then a separate generation turns them into prose. The public assignments themselves are held out of supervised training. Comparisons that informed follow-ups are development evidence.

## What to open

Use the offline results book on the mini for the actual answers. For a blind round, open a generated panel before looking at the answers. Results are private, not a leaderboard submission. `weights.json` identifies the exact six adapters; use the instructions in README.md to run from the mini.

The two-pass answers made with base, choice03 and news07 average 175.0, 153.8 and 126.7 words respectively. All rewrote all 30 drafts. News07 had zero missing checked literals (matched numbers, options and code spans); this is not a factual accuracy score. One example in item 17 changes who is worried because the intermediate notes omit the subject. The claim reviewer uses the same DeBERTa model as an earlier training filter, and scored that problematic sentence highly. Read both sides.

| System | ASSET SARI (359) | Same completed subset (321) |
|---|---:|---:|
| Inkling |49.26|49.24|
| align05 |48.98|48.90|
| Inkling with Press brief |48.95|48.93|
| Inkling with Stop Slop |48.52|48.64|
| Inkling with No AI Slop |48.18|48.22|
| Nemotron |47.30|47.23|
| press06 |47.16|47.05|
| Cadence |36.27|36.50|
| Source unedited |20.73|20.64|

The 95% paired bootstrap interval for align05 minus Stop Slop is [−0.08, +0.99]; for align05 minus Inkling it is [−0.56, −0.01]. The comparison on the subset of completed responses was added after seeing truncations. Cadence had 36 unfinished outputs, press06 two and No AI Slop one.

## Engineering verification

The six exported adapter files were checked against their SHA-256 digests. Ruff passed. Three focused editor/scorer tests passed. We exercised the editor on a new file through the Modal CLI, and checked task navigation, side-by-side output selection, claim rendering and private voting in headless Chrome on the mini. No smoke-test votes are counted as preferences.

The Halo 1.3.0 Hopper image on Modal reported 725 passes, 26 failures, 19 errors and four skips in the conventions/Redline run. Issues included the container's kernel port range and missing /proc/self/clear_refs. A separate ARM Linux CPU environment on the mini reran the eleven affected Halo modules: 197 passed and three failed. We ran those three on untouched base d18283633f241412d888c2d9a3c3858698be38bd with public model configuration access. The two configuration fetches then passed. The gpt_oss case in test_ep_grad_scoring.py::test_routing_pinned_on_its_own_picks_changes_nothing still failed the >0.9999 cosine threshold for model.layers.0.self_attn.k_proj.bias, as it did in the Hopper image. There were no changes under halo/ or tests/. Do not describe the entire suite as green.

## Redline · single-pass technical editing (internal checkpoint cut08)

Protocol: [def300fe](CUTLINE.md). The first complete one-epoch candidate was cut08. This is a positive result on matching archival prose **for reconstructed assistant drafts**. It is not a win on real revision histories, ASSET simplification or demonstrated reader preference.

| System | Draft SARI (150) | Strict flags on drafts | Flags overall (300) | Exact proof (60) | Exact recovery (60) | History SARI (30) |
|---|---:|---:|---:|---:|---:|---:|
| Cutline | 64.57 | 2 | 3 | 57 | 48 | 37.64 |
| Inkling | 53.46 | 5 | 12 | 46 | 1 | 41.27 |
| No AI Slop + Inkling | 55.15 | 8 | 17 | 39 | 2 | 43.27 |
| Stop Slop + Inkling | 53.56 | 4 | 14 | 37 | 2 | 41.98 |
| Cadence | 50.93 | 77 | 151 | 0 | 0 | 35.63 |
| Nemotron | 41.59 | 26 | 50 | 38 | 0 | 31.15 |
| Unedited input | 23.54 | 0 | 0 | 60 | 0 | 30.10 |

The primary lift is +11.11 SARI over the original model, with a 95% matched bootstrap interval of +8.45 to +13.73 by paragraph and +8.53 to +13.53 by file. Against No AI Slop, the strongest other system, it was +9.42 (+6.80 to +11.99 by paragraph). Intervals are unadjusted. Full scores are included in cut08-results.json. The controlled recovery result was measured on scripted filler; don't generalize it to natural edits. Prompt guides wrap the same task in the source author's instructions. The two external models use the pinned settings in engine.py, not Inkling's greedy decoder.

On 150 reconstructed drafts, the adapter reduced 9,673 words to 7,490. It copied 17 inputs unchanged, reproduced one archive text exactly, and had 35 cue mismatches. Reference phrasing is not uniquely correct. Our strict checker counts formatting differences: in 69 of Cadence's 77 flagged drafts the second pass over the raw strings found no unmatched number, option, abbreviation or code substring after ignoring spacing and backticks. That secondary heuristic cannot confirm factual fidelity. Rejecting unfinished generations, changed literals, odd backticks or changed counts of numbers withheld three Cutline drafts, for 64.15 guarded SARI. This fallback is separate from the model score.

ASSET regression: 45.11 vs 49.26 for the base; difference interval [−5.26, −3.08]. Cutline copied 66 of 359 and truncated one. On a small additional diagnostic it returned five of eight wordy short passages unchanged and all six clean controls unchanged. It changed an explicit option in the notes task from `--ttl` to `--cache-ttl` and introduced `--cache`. Don't use this checkpoint to author arbitrary commands.

Training took 154.8 seconds in the Halo trainer on an H200 (outside initialization, archival work or scoring), loss 0.473, development loss 0.3086. No reader votes are counted in these numbers. [Reproduction and weights](REPRODUCE.md).

With shuffled batches, SARI was 64.95 vs 53.60 (seed 43) and 65.05 vs 53.32 (seed 44). Counting the primary run, the three-run mean was 64.86 vs 53.46. All runs lost to base on real historical revisions. Shuffling changes left padding and batch peers under greedy decoding. This is not independent retraining.

Comprehension diagnostic: Gemma and Qwen answered 59/60 correctly in both option orders for the raw sources, base Inkling and Cutline; each abstained on all 60 blank controls. Both missed the same question about Atlas and Finch even for the source. That test never queried the name of the cache option, and cannot rule out the observed fabrication.

## Follow-up: prefer an edit over a copy

On 120 fresh drafts generated by Gemma from unused paragraphs of the same three projects, cut08 scored 61.24 SARI, ahead of No AI Slop (55.39), Stop Slop (54.56), Inkling (54.46), Cadence (49.90) and Nemotron (41.77). The paired gain over the base was +6.78, 95% interval by file +3.15 to +10.00. This is an additional set from the same population, not an independent source of human preferences. It uses disjoint paragraphs, not necessarily disjoint files.

We also trained line09 using [760 constructed preferences](LINEEDIT.md) across 14 projects. Seed 42, 729 train / 31 development. The new adapter scored 58.10 on these drafts; the paired difference from base included zero, and six drafts tripped the strict literal check against four for Inkling. It copied 25/120 drafts, versus 12/120 for cut08, and recovered 17/40 controlled edits, versus 31/40. Even though it fixed the option on the cache example, we do not recommend replacing cut08. SMPO's development reward accuracy was 0.032. The algorithm, objective, examples and schedule differ; this is not evidence that preference learning in general fails.

For the 120 fresh drafts, requiring clean technical tokens and trying the original model when cut08 copied or failed its checks gave 62.84 SARI (104 initial responses, 15 retries, 1 unchanged fallback). The same policy using line09 as the fallback scored 61.50. These are routing simulations over recorded answers and are not the headline raw model measurements.

The Cutline vs line09 difference alone was inconclusive (file interval for line09 minus Cutline −7.21 to +0.85). Retain Cutline because it cleared all predefined checks on these fresh cases.

The external IteraTeR check scored 35.95 for both adapters vs 39.42 for Inkling. Grouping whitespace-normalized inputs by intent (198 distinct tasks with one or more references) gave 36.09, 36.13 and 40.10 respectively. Both adapters also lost to Inkling on ASSET.

Exploratory paired diagnostic: send the same editing instruction on 270 archival originals and their wordy drafts, separately. Cutline left 240 originals unchanged, shortened 240 drafts and did both with the checked literal sets intact in 208 pairs. Line09 did both on 190 pairs, Inkling on 4, Nemotron and Cadence on 0. The guarded retry with plain Inkling did both on 11. Exact copying is not always preferable, and the additional diagnostic reuses earlier cases. See followup-results.json.

## General editing and the rewrite panel

Folio used 2,317 examples before the train/development split. Every target traces to a snapshot before November 2022; that filter does not prove authorship. The set included human sentence edits, aligned Wikipedia sentences, paragraph revisions and 290 artificial single-error repairs. Halo trained a rank-16 adapter from the original Inkling 2 Mini for one epoch, seed 42. See [the design](FOLIO.md) and [aggregate measurements](folio10-results.json).

| Task | Plain Inkling | Cutline | Folio |
|---|---:|---:|---:|
| Clarity and fluency · IteraTeR, 265 | 39.42 | 35.95 | 35.86 |
| Simplification · ASSET, 359 | 49.26 | 45.11 | 29.24 |
| Correction · JFLEG, 732 | 65.36 | 58.44 | 55.55 |
| Correction · same JFLEG rows, GLEU | 62.32 | 58.77 | 56.23 |
| Technical drafts · 120 | 54.46 | 61.24 | 55.63 |

Higher is better. Except where labeled GLEU, scores are corpus SARI, measuring agreement with reference edits on which words and phrases to add, keep or delete. Both metrics can penalize good paraphrases. None measures reader preference. JFLEG excludes 15 of 747 rows and uses a shared tokenizer, so the scores cannot be compared with leaderboard entries.

The primary difference for Folio vs plain Inkling was −3.56 points (paired 95% interval by document −5.08 to −1.48). Against Cutline it was −0.09 (−0.45 to +0.69). Grouping repeated prompts into 198 distinct tasks did not reverse the result: 40.10 plain, 36.09 Cutline, 36.01 Folio. One IteraTeR reply per model, one ASSET reply for each adapter and two plain Inkling JFLEG replies were incomplete. We scored them all.

Cutline looked stronger on fluency in isolation. Routing clarity to plain Inkling and fluency to Cutline scored 39.17 on the exploratory rows, then 40.90 on 258 unused development rows from 27 other documents. On those documents plain Inkling scored 42.90, Cutline 38.36 and Folio 36.98. The split lost 2.00 points to plain Inkling (95% document interval −3.89 to −0.06). We rejected this split.

Desk uses plain Inkling first on the four sentence sets below. When output is incomplete or protected literals change it tries Cutline, then returns the input if neither passes. This is a post hoc replay of the CLI with saved responses. The checks can reject valid edits, miss meaning changes and do not prove that a sentence is correct.

| Set | Desk SARI | Cutline alone | Plain Inkling alone | Retried | Both withheld |
|---|---:|---:|---:|---:|---:|
| IteraTeR test | 39.53 | 35.95 | 39.42 | 8 | 2 |
| IteraTeR development | 42.19 | 38.36 | 42.90 | 9 | 4 |
| ASSET | 49.19 | 45.11 | 49.26 | 7 | 2 |
| JFLEG subset | 65.10 | 58.44 | 65.36 | 12 | 7 |

For the original 30-draft prose panel, Folio copied 27 drafts unchanged. The second, exploratory panel tests Desk's explicit rewrite mode. It accepted two Folio outputs, used plain Inkling on 25 and kept the input on three. Neither the number of changed drafts nor a result from that panel would establish a win for Folio alone. No independent human votes at preparation time. The two panels have distinct private keys.

## Blind reader study

Use **redline-rewrite-panel.zip** for the editor with the retry enabled. Give three independent readers one different HTML each. They should not see the scorecard, discuss the drafts or consult the originals until they finish. Each reader sees all 30 drafts once, against ten outputs from each opponent. Across the panel, each prompt meets each opponent once. Each side appears equally often. Return one final downloaded JSON per reader. No names needed. Save progress before closing; the file works offline.

Opponents: GPT-6.2 Astra, Claude Opus 5.5 and Gemini 4 Neon, as named by [Slashy](https://labs.slashy.com/prose-test.json). The answers are archived, not live API calls. We verified the same draft and user instruction. Providers' generation settings and serving details are unknown. The comparison is of a system which can retry against one published response per opponent. Treat these 30 prompts as exploratory: they informed development and the retry decision.

The earlier **redline-blind-panel.zip** tests raw Folio. Keep that study separate, with different readers if run. The private key for each stays on the mini. Neither historical preferences, team pilot feedback, automated scores nor browser tests count as votes. Report wins, losses, ties, neither and coverage separately for each opponent. With three readers there is just one judgment per pairing. Do not treat the 90 judgments as 90 independent people.

## General paragraph editing • ten development examples

Two instructions, same base model, one batch. The general editor starts with the more direct instruction. If a response drops a detected qualification, changes a protected literal or stops early it tries the lighter instruction, then returns the input if both fail. The qualification check was added after seeing a tentative shipping recommendation become a command. It also blocked some useful changes, since words like “may” can be filler. This check cannot establish meaning preservation.

On these ten hand-written examples, the final replay took 398 words to 280. Two drafts stayed exactly the same. No labelers scored these examples, brevity is not a quality score, and these examples shaped the design. The live service can differ from these batched outputs.
