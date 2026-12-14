# Redline | editing AI-generated documentation

- Track: ft-inkling · Best-use track: modal
- Model: thinkingmachines/Inkling-2-Mini
- Team lead: @misbahsy
- Branch of the public fork that holds the final code: work
- [Launch post on X](https://x.com/MisbahSy/status/2132383690668044289)

## What changed and why

Our goal is to make Redline the best editor for AI-generated drafts, wherever they come from. We started with technical documentation because cutting filler is only useful if the instructions still work. We trained an attention adapter with Halo using archived documentation as targets. Clean proofreading examples teach restraint alongside deliberate expansions, real revisions and scripted clutter. No prompt skill or fallback is applied in the reported scores.

## Result

Mean corpus SARI on 150 reconstructed drafts: 53.460582 → 64.856755. Greedy bfloat16, reasoning off, batches of 32, up to 320 generated tokens. One H200 per evaluation, timed with the release files cached. Three paired orderings of one model trained with seed 42, packed length 4096, batch 1, one epoch.

| Seed | Draft SARI | Historical SARI | Exact repairs / 60 | Clean kept / 60 | Literal flags / 300 ↓ | Incomplete / 300 ↓ |
|---|---:|---:|---:|---:|---:|---:|
| 42 | 53.4614 → 64.5730 | 41.2723 → 37.6434 | 1 → 48 | 46 → 57 | 12 → 3 | 0 → 0 |
| 43 | 53.5974 → 64.9498 | 41.7225 → 39.7266 | 1 → 48 | 46 → 57 | 12 → 4 | 0 → 0 |
| 44 | 53.3230 → 65.0475 | 41.8452 → 39.7266 | 1 → 48 | 47 → 57 | 12 → 2 | 0 → 0 |

## How to reproduce

```bash
python -c "from huggingface_hub import hf_hub_download; import subprocess,sys; sys.exit(subprocess.call([sys.executable,hf_hub_download('misbahsy/redline-docs','redline.pyz',repo_type='dataset',revision='2c4bd4bf34e53fcf7ac63d396173050f7847888f',token=False),*sys.argv[1:]]))" --adapter cut08 --seed 42
```

One H200, about 6 minutes per warm run. Replace cut08 with base for the control. Repeat with seeds 43 and 44. [Training and data](../redline/REPRODUCE.md) · [Writeup](https://huggingface.co/spaces/misbahsy/redline).

## What it builds on

White Circle Halo, Inkling, Qwen, Gemma, DeBERTa, [the upstream documentation projects](https://huggingface.co/datasets/misbahsy/redline-docs/blob/main/SOURCES.md), SARI and SacreBLEU. Additional comparisons: Cadence, Nemotron, No AI Slop and Stop Slop.

## Limits

The original model won on historical edits and general sentence editing. The prompt expansions are synthetic. A literal check can miss a changed condition. No human preference claim.

## Acknowledgment

- Rules read and accepted by: @misbahsy, 2026-12-13
