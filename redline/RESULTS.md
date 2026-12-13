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
