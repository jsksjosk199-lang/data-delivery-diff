# Data Delivery Diff

**See what changed outside the scope of a CSV update.**

Your supplier file was regenerated to update prices. The rows moved, a number was reformatted, and one product silently changed status. Compare using the record key and approve the scope field by field.

## Try it

Run from the repository root with Python 3.10 or later.

```shell
python skills/data-delivery-diff/scripts/data_delivery_diff.py examples/before.csv examples/after.csv --key sku --key market --allow-column price --numeric price
```

The command shows two permitted price edits and flags the status change for `001 / ca`. Row and column reordering are ignored. Numeric comparison treats decimal representations such as `14.00` and `14` as equal. Exact text keys preserve identifiers such as `001`.

Add `--format json` to consume keyed changes and line numbers in CI. Keys must be unique and nonempty. The UTF-8 CSV files need header rows. Empty numeric cells differ from zero. New and removed rows need explicit approval, and schema edits always appear outside the option scope.

## Use it with an agent

Copy `skills/data-delivery-diff/` into your client's skills directory. Example request “Only prices should have changed between these two exports. Compare by SKU and market and flag any other edits.”

Exit 0 means all changes were within the declared scope, 1 means at least one needs review, and 2 indicates an invalid input or option. The checker compares local data without modifying either version.

```shell
python -m unittest discover -s tests -v
```
