---
name: data-delivery-diff
description: Compare two local CSV exports by record keys and flag edits outside the declared change scope. Use for a regenerated data delivery, table migration, or approval check when specified columns or record additions are expected.
---

# Data delivery diff

1. Identify the prior approved CSV, the candidate, and the stable business key. Use multiple `--key` flags for a composite key. If the key is nonunique, ask what identifies a record or report that the check cannot yet run.
2. Include `--allow-column` only for columns the requested change permits. Include `--allow-add` or `--allow-remove` only for authorized changes to record membership. Preserve source IDs as exact text. Use `--numeric` selectively for measures where equivalent decimal formatting is acceptable.
3. Resolve `scripts/data_delivery_diff.py` relative to this skill and run `python <script> <prior.csv> <candidate.csv> --key <column> --format json` with the chosen flags.
4. Review every `allowed: false` item and cite its key, column, and available source line. Report the number of allowed edits too. A schema change always receives review. The output can contain cell values. Check audience and scope before sharing it.

Exit 2 means the data or comparison options are invalid. Resolve invalid keys or data types before drawing conclusions from any partial run.
