# Printers

Your fleet of machines. Each printer has a manufacturer, model name, bed size
(free text) and notes.

![The Printers page; the second printer is flagged as overdue for maintenance](../images/screens/printers.png)

## Per-printer cost overrides

Each printer may override any of the 11 cost settings from
[Settings](settings.md) (for example `printer_cost`, watts, electricity rate). A
blank field means “use the global value”; on edit, sending a blank removes that
override. The printer's resulting machine rate is shown with it, and models can
be previewed on that printer ([Cost engine](../cost-engine.md) has a worked
example).

## Maintenance tracking

Record the **last maintenance** date (`YYYY-MM-DD`, a real calendar date; blank
means not recorded).

A printer whose last maintenance is older than the **maintenance period** (set
under Settings → Other Settings; blank turns the flag off) gets a red border and a
“due: N days ago” chip on its card, and its edit form opens with a red
“maintenance overdue” banner pointing at the date field.
