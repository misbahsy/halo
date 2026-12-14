---
name: redline-edit
description: Use the Redline adapter to shorten English README, CLI, API and tutorial paragraphs, or to proofread them without rewriting clean text. Use for existing technical prose, not drafting from notes.
---

Select a complete prose paragraph of at most 250 words. Keep headings, front matter, tables, indented examples, fenced code and references outside the model. Preserve the surrounding Markdown when applying the edit.

Use `edit` for a wordy draft. Choose `proof` for proofreading, polished prose or a minimal-change request. Use a fresh output path. Run the following from the skill directory when the user has authorized Modal for this text; the command sends the named paragraph to their Modal account and uses an H200:

```bash
uvx --python 3.12 modal run scripts/redline_modal.py --source /absolute/draft.txt --dest /absolute/revision.txt --mode edit
```

In a Halo 1.3.0 Hopper environment with the Redline runner already downloaded, use `python redline.pyz --source /absolute/draft.txt --dest /absolute/revision.txt --mode proof` for local inference. The adapter needs the full Inkling 2 Mini base. Do not represent an unavailable runner or a manual edit as a model result.

Read the old and new paragraphs together. Check the actor, order, conditions, units, optional steps, exact identifiers and scope of negation. An identical result can mean the guard withheld a change; check the log. Keep the original where an edit changes meaning. Give the user the requested text or a focused patch; explain any substantive unresolved ambiguity.
