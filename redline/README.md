# Redline

Our goal is to make Redline the best editor for AI-generated drafts, wherever they come from. We started with technical documentation because cutting filler is only useful if the instructions still work.

Redline is an attention LoRA for [Inkling 2 Mini](https://huggingface.co/thinkingmachines/Inkling-2-Mini). The technical checkpoint is `cut08`. Across three batch orders it scored 64.86 vs 53.46 SARI on 150 reconstructed drafts; the original model won on 30 historical revisions, 41.61 vs 39.03. These are reference-based tests. We have not established a human preference win.

[Explore the 300 cases](https://huggingface.co/spaces/misbahsy/redline) · [Model](https://huggingface.co/misbahsy/redline-inkling) · [Data and evaluator](https://huggingface.co/datasets/misbahsy/redline-docs) · [Results](RESULTS.md) · [Protocol](CUTLINE.md)

## Agent skills

Copy the folders in [skills](skills) to your Codex skills directory or your project's `.agents/skills/`. Alternatively, [download the zip](https://huggingface.co/spaces/misbahsy/redline/resolve/main/redline-skills.zip) and extract both folders there. Restart the agent to discover them.

- `$redline-edit Shorten this README paragraph without changing the examples.` Uses the adapter on one H200 through your Modal account. For proofreading, ask it to use proof mode.
- `$redline-review Check this documentation diff for lost conditions or changed defaults.` No GPU needed. The review compares claims rather than predicting a new paragraph.

## Use the technical model

From a stock Halo 1.3.0 Hopper image on one H200, with up to 250 words in draft.txt:

```bash
hf download misbahsy/redline-docs redline.pyz --repo-type dataset --revision 2c4bd4bf34e53fcf7ac63d396173050f7847888f --local-dir /tmp/redline
python /tmp/redline/redline.pyz --source draft.txt --dest revised.txt --mode edit
```

The adapter is 15.5 MB; the first call also downloads the full Inkling 2 Mini model. Use a fresh destination. Mode `proof` requests minimal edits. Both modes keep the original on detected literal changes. Review conditions and responsibilities yourself; literal checks cannot guarantee factual accuracy.

[Reproduce training and evaluation](REPRODUCE.md). Redline's separable code and configurations are Apache-2.0; Halo and third-party materials retain their licenses. See the [pinned sources and notices](https://huggingface.co/datasets/misbahsy/redline-docs/blob/main/SOURCES.md). The remainder documents development and additional experiments, not the competition score.

## Earlier experiments


Use Python 3.12 and Git for source preparation. Run from the root of the competition checkout. Use an empty data directory outside it. No login tokens are needed inside Modal: every input model is public and pinned. No code in the source repositories is executed.

```bash
python3.12 redline/snapshots.py ../redline-data/sources
python3.12 redline/corpus.py ../redline-data
python3.12 redline/shortlist.py ../redline-data
uvx --python 3.12 modal run redline/launch.py::inputs --folder ../redline-data
uvx --python 3.12 modal run redline/launch.py::review --folder ../redline-data
python3.12 redline/pairs.py ../redline-data
python3.12 redline/audit.py ../redline-data
uvx --python 3.12 modal run redline/launch.py::train --folder ../redline-data --name first
uvx --python 3.12 modal run redline/launch.py::compare --folder ../redline-data --name first
```

For the two-step smoke test only, run `uvx --python 3.12 modal run redline/launch.py::main`. These artificial CLI fixtures never enter the real dataset. The training launcher reuses only the pretrained model cache. The training job writes the recipe and LoRA checkpoints to the private Volume `halo-redline-cache` under `runs/<name>`. A fresh name is required each time. To retrain with the identical corpus use the frozen selected.jsonl, since regenerated prompts and reviewer decisions can vary. On a clean Halo 1.3.0 Hopper image the single-card entry point is `python redline/train.py /path/to/selected.jsonl /path/to/new-output`; mount writable scratch at /mnt/redline and point HF_HOME to /mnt/redline/hf.

## Data lineage

The author and committer timestamps of every pinned snapshot must be earlier than 2022-11-01 UTC. The date is the snapshot date, not the first publication date of each paragraph. Markdown and CNXML extraction drops markup and normalizes whitespace. The target's SHA-256 identifies it. Each row keeps its source URL, license, section, and date. Copy the generated licenses directory with any exported corpus.

Deno is reserved for transfer evaluation. Any 12-word span already encountered gives the earlier example priority; Deno is scanned first. The development split used for validation loss is separate from this reserved collection. The overlap check can't rule out paraphrases or prior exposure during pretraining.

## Editorial criteria and limits

Qwen3-4B-Instruct-2507 creates notes or weaker drafts. Qwen3-14B screens pairs without publisher labels. These are related models, so their judgments can share errors. Label A means a strong paragraph and usable input; B means a strong paragraph with a flawed input; C is rejected. We exclude additional passages after spot review. A pairs must pass lexical checks, including matching numbers and preserving inline code. For a subset of B paragraphs we discard the input completely, then use either the original or a deliberately padded version as the editing assignment. The additions are synthetic, and padded examples should be evaluated separately from real editing. The last stage limits any project to at most one sixth of a sufficiently large pool. The pipeline does not infer the provenance of the base model's pretraining data or guarantee every target is error-free.

## Attribution and scope

- MIT: The Rust Programming Language by Steve Klabnik, Carol Nichols and contributors (MIT option), Vue guide, FastAPI, Jekyll, Deno manual. See included notices.
- CC BY 4.0: [OpenStax Astronomy 2e](https://openstax.org/details/books/astronomy-2e), [OpenStax Psychology 2e](https://openstax.org/details/books/psychology-2e), and content based on [Open Source Guides](https://github.com/github/opensource.guide) by its authors. Excerpts reformatted; input variants added. [License](https://creativecommons.org/licenses/by/4.0/).
- CC BY 3.0: [Google Engineering Practices](https://github.com/google/eng-practices), excerpts reformatted with synthetic prompts. [License](https://creativecommons.org/licenses/by/3.0/).
- CC0: text from 18F articles and content guide, and US plainlanguage.gov guidelines. Images, web design assets and quoted blocks are excluded by design.

## Smaller editorial experiment

After the 344-row build, run:

```bash
python3.12 redline/editorial.py ../redline-data
uvx --python 3.12 modal run redline/launch.py::train --folder ../redline-data/editorial --name editorial01
uvx --python 3.12 modal run redline/launch.py::compare --folder ../redline-data/editorial --name editorial01
```

The frozen selection in editorial.json uses SHA-256 keys. It requires the original 344-row input. Values are either "draft" (keep Qwen's notes), "keep" (use the archived paragraph as input too) or a new synthetic rough draft written by the coding assistant. The latter paraphrase whole passages, avoiding canned filler insertions. Labels always use the unmodified extracted passage.

This is a judgment sample. Look for self-contained examples with an explanation, concrete consequence, procedure or decision. Exclude references to unseen figures or preceding arguments, inflated language, vague claims and unfaithful notes. We inspected the selected pairs; there was no independent human panel. Use a file at most once, at least eight GitHub owners, and no more than a sixth of the pool per owner. An owner is a proxy for editorial diversity, not an author. The same institution can be represented by multiple owners.

Both experiments start with unmodified Inkling. For 48 or fewer rows use one instead of four microbatches per update so warmup doesn't take most of the run. The sample size, task balance, inputs and effective batch size all change, so differences cannot be attributed to curation alone. Do not compare validation losses between different splits. Preserve the original notices in ../redline-data/licenses.

## Writing prompt baselines

Run `uvx --python 3.12 modal run redline/launch.py::skills --folder ../redline-data`. The launcher reads [Peter Yang's No AI Slop](https://github.com/petergyang/no-ai-slop/tree/000650b156983f5159695b441477f4e63b25dc85) and [Hardik Pandya's Stop Slop](https://github.com/hardikpandya/stop-slop/tree/8da1f030185bdfe8471220585162991eaeb970e9), including their linked editorial reference files, from fixed revisions. Each set of instructions precedes the same six tasks in a user message to base Inkling. Request final copy only, overriding any requested change summary. The prompt text is evaluation context, never a training target.

All five variants use greedy decoding with a 160-token limit and no reranking. The two guides use longer input contexts. This tests single-pass use as writing prompts, not a multi-step agent with tools. These examples are exploratory, not the competition score; do not optimize on them and then call them a fresh test.

## Third experiment: revise an imperfect draft

Use the same data directory as the earlier two builds and the frozen input files when repeating the measurements. Stack Exchange votes and live query results can change. The engine uses vLLM 0.35.0 for other models; Inkling uses Transformers on the Halo 1.3.0 image. See [PROTOCOL.md](PROTOCOL.md) for the fixed grading plan. The public comparisons are for research; never redistribute a checkpoint supplied by another author as our own.

```bash
python3.12 redline/archive.py ../redline-data
python3.12 redline/arena.py ../redline-data
python3.12 redline/social.py ../redline-data
python3.12 redline/desk.py ../redline-data
python3.12 redline/revision.py ../redline-data build
uvx --python 3.12 modal run redline/engine.py::main --folder ../redline-data --name reverse --model qwen
python3.12 redline/revision.py ../redline-data prepare
python3.12 redline/revision.py ../redline-data retry
uvx --python 3.12 modal run redline/engine.py::main --folder ../redline-data --name retry --model small
python3.12 redline/revision.py ../redline-data prepare second
python3.12 redline/sieve.py ../redline-data
uvx --python 3.12 modal run redline/engine.py::batch --folder ../redline-data --pairs regate:review,sieve:qwen
python3.12 redline/revision.py ../redline-data pack review final
python3.12 redline/check_revision.py ../redline-data round3
```

The two generators are Qwen3-30B-A3B-Instruct-2507 and Qwen3-4B-Instruct-2507; the latter retries candidates whose first inputs failed mechanical checks. Preserve the dated target. Qwen3-14B grades pairs without publisher labels. Require a standalone A on the first line; an explanation after that line isn't a new grade. A stricter Qwen3-30B pass asks two binary questions about the original's independence and the fidelity of the proposed edit. Related models can share errors. A separate short list in sieve.py covers historical revision IDs following inspection; a small number of previously curated drafting and proofreading examples are reserved first. The cap counts projects and communities, not individual authors. The split for development loss is not a representative sample of independent sources.

References include high-scoring pre-November 2022 Stack Exchange answers from communities distinct from the public prose test, and [IteraTeR](https://arxiv.org/abs/2203.03802) by Du et al., October 24, 2022 snapshot. The Stack Exchange API reports the last edit timestamp, not a cryptographic history. Formatting and markup were normalized. Retain author, link, license version and modifications for each answer. IteraTeR's card marks the dataset Apache-2.0; original source terms can differ. The card alone does not establish permission to republish every embedded passage. No benchmark answer is a training target.

### Build the comparison files before launching a candidate

```bash
uvx --python 3.12 modal run redline/launch.py::write --folder ../redline-data --name public --guide all
uvx --python 3.12 modal run redline/launch.py::write --folder ../redline-data --name desk --guide all
uvx --python 3.12 modal run redline/engine.py::main --folder ../redline-data --name public,desk --model cadence,nemo
python3.12 redline/reader.py ../redline-data match public calibration
uvx --python 3.12 modal run redline/engine.py::main --folder ../redline-data --name public-calibration --model gemma,mistral
python3.12 redline/reader.py ../redline-data score public calibration
python3.12 redline/questions.py ../redline-data create controls base baseno-ai-slop basestop-slop cadence nemo
uvx --python 3.12 modal run redline/engine.py::main --folder ../redline-data --name controls --model gemma,mistral
python3.12 redline/questions.py ../redline-data score controls gemma mistral
```

The Prose test comes from [Slashy](https://labs.slashy.com/prose), the Cadence comparison uses [Abhishek Eswaran's Cadence-9B](https://huggingface.co/abhisheke203/cadence-9b) (CC BY-NC 4.0), and the social assignments use released outputs from [Posel](https://huggingface.co/datasets/poseljacob/tweet-human-vs-ai-v5) and [swunicorn](https://huggingface.co/datasets/swunicorn/ugc-script-arena-v1). Model revisions are pinned in engine.py, pilot.py and launch.py. The comprehension probe (added after inspecting the baselines) asks each fact twice with reversed options plus an unknown option. Both orders have to be correct. Recovery is a separate exploratory metric based on word bigram set F1 against the original Stack Exchange answer. Reproducing the human's exact phrasing isn't necessary for a good rewrite. The two model graders disagreed with the original panel more often than they agreed in calibration. Do not treat their results as human scores.

### Train, compare and use the result privately

```bash
python3.12 redline/experiment.py ../redline-data voice03 sft
python3.12 redline/experiment.py ../redline-data choice03 smpo
python3.12 redline/release.py ../redline-data/exports voice03
uvx --python 3.12 modal run redline/launch.py::edit --run voice03 --mode edit --source ../draft.txt --dest ../revised.txt
```

Use unique names for a new run. The two training commands also schedule generation and scoring. Use `--phase generate`, `--phase judge`, or `--phase score` to resume at a later stage. Existing outputs aren't overwritten by generation. A private adapter is loaded on top of the pinned Inkling model; this is not a standalone model download. The writing modes are edit, draft, and proof (one short passage at a time). The reader panel in the data directory is a private review tool, not a collection of human votes.

SMPO here trains from the same original model, using the editing subset only. A chosen answer is an archived passage and the rejected answer simply repeats the imperfect draft. The chosen SFT ratio is 1; this keeps cross-entropy on the chosen side, plus a scheduled pairwise loss. SMPO and SFT use different subsets, learning rates and epochs, so this comparison doesn't isolate the causal effect of the preference loss.

### Additional cleaned run

After identifying instruction echoes in the reconstructed input, we added an exploratory data ablation. Reproduce only with the frozen third pool (the exclusions use indices checked against its hash):

```bash
uvx --python 3.12 modal run redline/alignment.py::main --folder ../redline-data
python3.12 redline/clean.py ../redline-data
python3.12 redline/experiment.py ../redline-data clean04 sft --training clean
```

Use DeBERTa-v3-large-mnli-fever-anli-ling-wanli (Moritz Laurer, revision pinned in alignment.py), in both directions, without the instruction. Require both entailment scores to be at least 0.65. A truncated pair cannot qualify. Optionally remove the last sentence of a synthetic rough draft only if this scores better, subject to the same numeric and identifier checks. Apply the manual exclusions and cap each project at 16. Model judgments can miss factual errors. The gate applies only to rough drafts; previously selected notes and proofreading examples are carried over. The resulting 116 examples include 68 reconstructed editing inputs, 42 notes and 6 keep tasks.

Use `uvx --python 3.12 modal run redline/checks.py` for the image checks. It mounts the matching repository sources, tests and documentation on top of the training image for the conventions suite. The training entry points use the Halo version in the pinned image directly.

### Follow-up comparisons: plain language, simplification and writing from notes

Start with the data directory from the preceding experiments on the mini. These are separate follow-ups, after earlier results were visible. Do not use the same directory for a second inference run. All commands below run from the checkout root with uv, Python 3.12 and Modal configured.

```bash
d=../redline-data
m() { local entry="$1"; shift; uvx --python 3.12 modal run "redline/launch.py::$entry" "$@"; }
python3.12 redline/asset.py "$d"
python3.12 redline/length.py "$d"
python3.12 redline/lessons.py "$d"
python3.12 redline/check_revision.py "$d" press
m train --folder "$d/clean" --name align05 --method aligned
m train --folder "$d/press" --name press06 --method aligned
m write --folder "$d" --name asset --run base --guide all
uvx --python 3.12 modal run redline/engine.py::main --folder "$d" --name asset --model cadence,nemo
m write --folder "$d" --name public,desk,asset --run align05
m write --folder "$d" --name column,columnwork,columnplain --run base
m write --folder "$d" --name column,columnwork,columnplain --run press06
python3.12 redline/trial.py "$d" project pressbase press06
uv run --no-project --python 3.12 --with numpy==2.2.6 --with sacrebleu==2.5.1 python redline/asset.py "$d" align05 pressbase press06
```

The ASSET files are pinned for noncommercial evaluation only. Never include them in a training set. The main score counts every output, including unfinished ones; a second column excludes all examples on which any of these systems failed to finish. See PROTOCOL.md for bootstrap details. Neither study measures search visibility. No detector is used for rewards or selection.

The news experiment uses only notes as inputs, always with pre-November-2022 positive targets. Use the pinned 30B Qwen model to compress the material. The earlier input-only pilot with the 4B model led to long continuations and was discarded. Exclude 10 rows with a first-person mismatch found in the 116-row clean dataset, then filter notes again for first-person inflections, numbers, length, code literals and prompt overlap. Notes at evaluation come from Inkling to avoid an extra inference dependency, so this is also a distribution shift.

```bash
python3.12 redline/news.py "$d" pool
python3.12 redline/news.py "$d" retry
uvx --python 3.12 modal run redline/engine.py::main --folder "$d" --name shortnotes --model qwen
python3.12 redline/news.py "$d" prepare
python3.12 redline/check_revision.py "$d" news
m train --folder "$d/news" --name news07 --method aligned
python3.12 redline/recast.py "$d" prepare
m write --folder "$d" --name outline --run base
python3.12 redline/recast.py "$d" write
for model in base choice03 news07; do
  m write --folder "$d" --name again --run "$model"
  python3.12 redline/recast.py "$d" assess "$model"
done
```

The first pass records the author’s perspective, quantities, conditions and examples. The second sees only the resulting notes, except when the first fails to stop, is empty, or drops a checked literal. The fallback then uses the original draft. A generated note is not ground truth. The first pass can still introduce, omit or reassign a fact. The demo prompt at the end of the list is not scored. Run `python3.12 redline/ballots.py "$d" choice03 ballot1.json ballot2.json` to count ballots from the same panel. Use at most one per independent reader, preserving the original anonymized answers; the tool cannot identify a second vote from the same person. Partial ballots count only answered cards.

### Using the editor

Run from the private checkout with a short text file (at most 250 words). `--run` names the run on the private Modal volume. Provide a new destination path. Try `edit`, `draft`, `proof`, `brief`, `press`, `recast` or `tight`. In tight mode the target word count is a request, not a hard limit. Check numbers, units and conditions in the result.

```bash
uvx --python 3.12 modal run redline/launch.py::edit --source ../draft.txt --dest ../edited.txt --mode tight --run choice03
```

Use `python3.12 redline/tight.py "$d"` to create the six developer examples. Run the same three generation calls as for ASSET above with the name tight (choice03 instead of align05). These are examples, not scores. The model sees the same product-specific instruction augmented with a budget of 48% of the input length, minimum 24 words. Run `python3.12 redline/trial.py "$d" judge align05 pressbase press06 againbase againchoice03` for the follow-up comparisons. This command combines the requests so each grader only loads once.

### Inspecting fidelity and comparing runs

All public reruns with an "again" prefix use the two-pass method. The first prompt makes notes with frozen Inkling. The second writes the answer with the indicated weights. This uses more compute than the single-pass rivals. The Press prompt is distinct. Finish with:

```bash
python3.12 redline/reader.py "$d" match public againnews07
uvx --python 3.12 modal run redline/engine.py::main --folder "$d" --name public-againnews07 --model gemma,mistral
python3.12 redline/reader.py "$d" score public againnews07
python3.12 redline/panel.py "$d" againnews07
uvx --python 3.12 modal run redline/alignment.py::inspect_edits --folder "$d"
python3.12 redline/book.py "$d" choice03 clean04 voice03 align05 pressbase press06 againbase againchoice03 againnews07
```

The private report is one offline HTML file. Select Prose for the 30 rewrites or Developer for the six documentation samples. The sentence inspection compares each source sentence to the entire rewrite and vice versa, within the model’s 512-token limit. For an overlength pair the code returns zero to trigger inspection. The two lowest scores in each direction are shown even if both are high. If the automated reader thinks a sentence is supported, that still does not certify it as true. No scores or drafts were changed by this analysis.

To repeat the original cleanup run, use `alignment.py::main` as the entry point now that this file serves two purposes. See weights.json for the adapter fingerprints. The full-size model and intermediate data remain outside this checkout.
