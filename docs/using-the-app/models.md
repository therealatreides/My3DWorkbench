# Models

A catalog of 3D-printable models with the filaments they use, any extra
materials, and a live cost. Models are searchable by name.

![The Models page with three models and their total costs](../images/screens/models-list.png)

## Fields

Name, purpose (`Personal` or `Profit`), filament needed (g), print time (hours),
labor (minutes), picture, description and notes.

## Filaments used

The model form lists every filament with a live stock badge and still allows
selecting an out-of-stock spool. Optionally pin the grams used per filament; when
a filament has no pinned grams, the model's total grams are split **evenly**
across its filaments when costing.

## Extra materials

Line items such as wood dowels, magnets or shipping boxes, each valued
**quantity × unit price** and added into the model's cost. Packaging and
shipping are ordinary line items rather than a separate concept. A model can have
up to 50 rows; each quantity and cost is capped at 1,000,000. Saving an empty list
clears them.

## Cost and suggested prices

![A model's cost breakdown with extra materials, suggested prices and the printer preview](../images/screens/model-detail.png)

Opening a model shows its full cost breakdown (material, labor, machine time and
extra materials) and suggested prices at 50/60/70% margin. The formulas are in
[Cost engine](../cost-engine.md). Everything recalculates when you edit a
filament, a model or a setting.

## Previewing on another printer

Any model's costs can be **previewed on any printer** using that printer's
setting overrides — see [Printers](printers.md).

## Saving

Editing a model replaces its filament associations and extra-material list. The
save button locks while saving, and saving a model whose name matches an existing
one asks “Save anyway?”.
