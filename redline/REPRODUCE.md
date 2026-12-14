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
