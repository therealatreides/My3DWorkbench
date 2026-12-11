# 3D Printing Resources

The **Resources** tab is a curated directory of common 3D-printing websites.
Use it as a quick starting point for finding printable models, creating and
slicing a design, troubleshooting a print, comparing filament colors, or
configuring printer software.

![The 3D Printing Resources page](../images/screens/resources.png)

The directory needs no account and does not send your inventory or model data
anywhere. Selecting a resource opens that website in a new browser tab. The app
does not endorse, control, or guarantee the availability of external sites or
their content.

## Managing the directory

The first start creates `resources.json` in the data folder beside the database
([where that is](../configuration.md)). Edit that file with any text editor,
then refresh the Resources tab to load the changes. It contains a top-level
`resources` list; each link needs non-empty `category`, `name`, `url`, and
`description` text. URLs must begin with `http://` or `https://`.

```json
{
  "resources": [
    {
      "category": "Find printable models",
      "name": "Example models",
      "url": "https://example.com/models",
      "description": "What this site is useful for."
    }
  ]
}
```

The supplied file is a starting directory based on the bookmark export and
common current tools. Add, remove, reorder, or recategorize entries as you
like. Keep a valid JSON backup: if the file has invalid JSON or a missing field,
the page shows the error instead of guessing or changing your file.

Use the search box to narrow the list by a site's name, category, description,
or web address.
