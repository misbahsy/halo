---
name: redline-review
description: Compare a technical documentation edit with the original for semantic drift, including edits produced by Redline. Use on a draft and revision or a documentation diff, even without model access.
---

Review the changed claims in context. If given a repository diff, use surrounding unchanged lines to resolve references. Read the original before judging the shorter wording.

Check each obligation as a tuple: actor, action, condition, timing, default and exception. Pay particular attention to changes that preserve the same tokens but reverse the dependency. “Run sync before the first import unless the cache is warm” is different from “Warm the cache before the first sync.” Check optional versus required actions and evidence versus speculation.

Compare inline code, flag values, link targets, file names, versions and units exactly. A quantity can still refer to the wrong operation. Check examples against the supplied interface documentation where available.

Return concrete findings in order of impact, with the affected passage and a minimal correction. If no material drift is found, say so briefly and distinguish comparison against the draft from verification against software. In review-only mode, leave the files untouched.
