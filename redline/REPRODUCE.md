## Run the technical editor on the mini

Use the private workspace from its root. The named input goes to the team's Modal account, and the result gets a new path. Supply one English paragraph of up to 250 words. Use `--mode safe` to return the original on a detected literal regression, `--mode cutline` for raw model output, or `--mode copyedit` for proofing. This is not a fact checker. Avoid relying on cut08 to draft from notes: in one check it invented an option.

```bash
uvx --python 3.12 modal run redline/launch.py::edit --source ../draft.txt --dest ../revision.txt --mode safe --run cut08
```

The private adapter is [misbahsy/redline-cutline-inkling](https://huggingface.co/misbahsy/redline-cutline-inkling/tree/f59a3d24d9caac80754280c8bb53b86cc75add90). The supplied adapter_config.json pins Inkling. release.py rewrites the training volume location in this metadata; the actual tensors are unchanged.

## Reproduce the single-epoch study

Use the 1.3.0 Hopper Halo image and one H200 per process. Mount the project root as /workspace with PYTHONPATH=/workspace. These repositories currently require owner access. The prebuilt dataset avoids any dependence on the synthetic generator sampling or external Git histories. No extra Python packages are needed by repeat8.py on this image.

```bash
hf download misbahsy/redline-cutline --repo-type dataset --revision 574c9533dbe9784633d0196215b52f2d389034a2 --local-dir cutline
hf download misbahsy/redline-cutline-inkling --revision f59a3d24d9caac80754280c8bb53b86cc75add90 --local-dir cutline/model
python redline/repeat8.py --data cutline --adapter base --seed 42
python redline/repeat8.py --data cutline --adapter cutline/model --seed 42
```

Repeat both commands with seeds 43 and 44. The first trial uses original order and 32 prompts per batch. The other two change batch order and padding, **not** the deterministic generation policy. Report these as numerical stress checks rather than three training runs. The three controls and adapters share one Modal app via launch.py::matched. The standalone scorer uses a plain Python implementation of the English 13a tokenization conventions. Compare against score8.py with NumPy 2.2.6 and sacrebleu 2.5.1 for paired intervals.

For retraining, train.jsonl in the dataset is byte-identical to the actual Halo input. The only changes in cut08.yaml from the executed recipe are the three paths for the input, output and base model. To pin the base rather than resolving its latest revision, use the snapshot below:

```bash
hf download thinkingmachines/Inkling-2-Mini --revision 5703cc202c340ac1bfcaa761345d5fd4cfc1d21c --local-dir cutline/inkling
sed 's|^model_name_or_path: .*|model_name_or_path: cutline/inkling|' redline/cut08.yaml > cutline/retrain.yaml
python scripts/training/sft.py cutline/retrain.yaml
```

The original job used `uvx --python 3.12 modal run redline/launch.py::train --folder ../redline-data/edition --name cut08 --method cutline`. For reruns, pick a new run name to avoid overwriting the checkpoint. train.py creates the same YAML with paths resolved to the private Modal volume. The job trained on 1,575 conversations; 66 were held back for development. The 300 evaluation items are separate.

Source reconstruction order: run library.py, mine.py, gate8.py and more.py with the data directory; use engine.py::batch with edgate:qwen,real8:qwen. Then cutline.py generate test / train; engine.py::batch with blind8:gemma,rough8:qwen; cutline.py pending test / train; alignment.py::edition for each split. Generate traps8.py before split8.py test and train. The original directory also contains the prior Redline holdout, ASSET and Slashy test inputs used for the overlap screen. Verify with audit8.py. Upstream Git availability and GPU generations can vary; the deposited files and hashes define this study.

The follow-up protocol is in LINEEDIT.md. It uses line9.py to create the new inputs and training subset, then launch.py::train with --folder ../redline-data/lineedit --name line09 --method lineedit. Like Cutline, it starts at the original base model. It does not train on independent human preferences.

For a **rough assistant draft**, use the experimental guarded retry with `--run cut08 --mode retry`. Only when the adapter copies verbatim or trips risk() does the same prompt go to the original Inkling. If neither rewrite passes the checks, the original is saved. For clean passages prefer `--mode copyedit`: the retry mode deliberately tries to avoid leaving text unchanged. Token preservation does not guarantee preservation of meaning. Offline results simulate routing over the saved batched replies; single-request generation can differ.

External check: transfer.py uses the October 24, 2022 revision of [IteraTeR human sentences](https://huggingface.co/datasets/wanyu/IteraTeR_human_sent) by Du et al. ([paper](https://arxiv.org/abs/2203.03802)). Only clarity and fluency labels are used (274 of 364). The content and overlap filters excluded nine more. It is a transfer diagnostic, not an official leaderboard result. Predictions use the intent label but not the human edit, and intervals resample by sentence or by document ID.

## Reader study

For preference evidence, give independent readers redline-cutline-ballot.html **before** they see the results or demo. Each round draws from all 150 rough drafts. The matched round chooses 12 at random against plain Inkling; the mixed round draws 15, three per competitor. Ask each reader to select the text they would publish after checking the input. Ties are allowed. Neither model names nor scores appear on the choice cards. This is light blinding: a reader inspecting source code can unmask it.

Ask for one saved round per reader. Use only the latest save from each round. Keep files private and store them away from the checkout. Run `python3.12 redline/ballot8.py ../redline-data ../votes/*.json` on the mini. The tally ignores unanswered questions, rejects duplicate saves and counts one net outcome per prompt and rival (split decisions tie). A reader may rate multiple prompts and readers can overlap, so do not report individual responses as independent trials. This tool cannot independently verify who took part. No generated or test votes belong in the report.

## Folio: general editing

See [FOLIO.md](FOLIO.md) for the study design. The mini's private data root is ../redline-data, outside git. Start with the earlier pools, frozen benchmark inputs and keys from the project. Use a separate working copy for a rerun: training and generation reject existing names. For the original run, the following commands describe the sequence. The training input and exported adapter hashes are in weights.json.

```bash
python3.12 redline/sources10.py ../redline-data
python3.12 redline/folio.py ../redline-data test
python3.12 redline/folio.py ../redline-data candidates
uvx --python 3.12 modal run redline/alignment.py::edition --folder ../redline-data --split folio
python3.12 redline/fold10.py ../redline-data
python3.12 redline/audit10.py ../redline-data
uvx --python 3.12 modal run redline/launch.py::train --folder ../redline-data/folio --name folio10 --method cutline
uvx --python 3.12 modal run redline/launch.py::paired --folder ../redline-data --name jf10 --run cut08
uvx --python 3.12 modal run redline/launch.py::write --folder ../redline-data --name public,itera,line9,asset,jf10 --run folio10
python3.12 redline/release.py ../redline-data folio10
uv run --no-project --python 3.12 --with numpy==2.2.6 --with sacrebleu==2.5.1 python redline/eval10.py ../redline-data
uv run --no-project --python 3.12 --with numpy==2.2.6 --with sacrebleu==2.5.1 python redline/unique.py ../redline-data base cut08 folio10
python3.12 redline/blind10.py ../redline-data build
```

The grouped check uses one prediction per unique input and intent, with all distinct references. Run it in a scratch copy to keep the earlier itera.unique.json. Inference uses greedy decoding. Batched results may differ from single requests. For an actual edit, give the output a fresh filename and supply up to 250 words:

```bash
uvx --python 3.12 modal run redline/launch.py::edit --source ../draft.txt --dest ../revised.txt --run folio10 --mode general
```

The task prompts are available as clarity, fluency, simplify, correct and natural. Only the last reproduces the blind comparison instruction. Distribute one distinct HTML from folio/study to each reader. Keep folio/private-key.json, folio/study.seed and pilot data on the mini. Receive one final JSON per assignment in a private directory. To tally:

```bash
python3.12 redline/blind10.py ../redline-data tally ../votes-folio/Reader-*.json
```

Confirm three distinct people completed the review independently and coverage is 30 per opponent. Unanswered items do not count; report ties and neither separately. A valid file does not prove participation by a human. Keep all pilot, preview and browser checks out of the panel.

Supplementary JFLEG diagnostic: run `uv run --no-project --python 3.12 --with numpy==2.2.6 --with sacrebleu==2.5.1 --with scipy==1.15.3 python redline/gleu10.py ../redline-data`. This downloads the hash-pinned [JFLEG scorer](https://github.com/keisks/jfleg/blob/d63069bc9dab8abd68055f243ca96abc45e5a5b4/eval/gleu.py) and runs it in an isolated Python process (default 500 reference draws, corpus GLEU × 100). Case-sensitive 13a tokenization is applied to the source, each reference and every response. These choices and the 732-row subset rule out direct comparisons with the leaderboard. This diagnostic is secondary to the specified SARI tests.

## Task-based editor and separate rewrite panel

Use `--run desk11` with an explicit mode. This is a policy over existing adapters, not new weights. It uses plain Inkling first for modes clarity, fluency, simplify and correct. It tries Cutline if the first response is incomplete or trips the literal check. Mode safe uses Cutline alone for technical edits. Mode natural uses Folio, then optionally Inkling, for an explicit rewrite. With the last mode, the editor retries if the result is unchanged, incomplete, or trips guard8.risk. If both fail, it returns the input. It does not verify the meaning. Do not use natural as a proofreader.

For the intent follow-up, run intent11.py on the data root, launch launch.py::paired with --name intent --run cut08 and launch.py::write with --name intent --run folio10, then run score11.py on the data root in the scoring environment. This reproduces the same batched, task-specific instructions used in the exploratory run.

The intent follow-up failed to beat the base. To replay the revised policy on the four general sentence sets with saved predictions, use:

```bash
uv run --no-project --python 3.12 --with numpy==2.2.6 --with sacrebleu==2.5.1 --with modal python redline/replay11.py ../redline-data
```

This intercepts inference in the actual CLI and checks each requested prompt against the recorded request. It is a post hoc simulation, with the original batch lengths and token limits, not a new independent evaluation. The general paragraph prompt is not represented by these four tests.

For the second reader study, use the same public.request.json, recorded public.base.json and public.folio10.json. The system does not see its rivals' responses during selection. desk11.py materializes the system outputs and generates a **separate key** under desk11/folio/. No tokens are shared between assignments or trials.

```bash
python3.12 redline/desk11.py ../redline-data
python3.12 redline/blind10.py ../redline-data/desk11 tally ../votes-desk/Reader-*.json
```

Never mix these votes with the first panel. Keep the results from each panel even if they disagree. Re-running in an empty directory generates fresh IDs, so always use the original private directory when tallying returned files.

## General paragraph mode

```bash
uvx --python 3.12 modal run redline/launch.py::edit --source ../draft.txt --dest ../revised.txt --run desk11 --mode general
```

For general paragraphs, the first request uses plain11.PLAIN with plain Inkling. An incomplete response, a changed literal or a lost hedge marker triggers a retry with folio.EDIT and the same base model. If the second attempt also fails, save the input unchanged. Markers are a coarse check: one hedge can mask the loss of another. For the ten development examples, run plain11.py with the data root, then launch.py::write with --name plain11 --run base and that root as --folder. Responses 0–9 are the lighter prompt, 10–19 the direct one. These are not the blind-study prompts.
