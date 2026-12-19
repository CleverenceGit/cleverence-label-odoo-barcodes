# How the module works

All the logic is in one file,
[`data/ir_actions_server.xml`](../cleverence_label_odoo_location_labels/data/ir_actions_server.xml).
It holds server actions of the type "Execute Code". Odoo runs that code with `safe_eval`, so it
has no `def`, `lambda`, `import` or `re`. That is why the code uses plain loops.

## The files

| File | What it holds |
|---|---|
| `data/ir_actions_server.xml` | The **Print labels** actions, one per Odoo model, and the shared steps they call |
| `data/settings_model.xml` | Six custom fields on the company (`res.company`): a print link and an edit link for each kind of label |
| `data/settings_views.xml` | The form **Inventory → Configuration → Cleverence Label**, where an administrator pastes the links |
| `data/visitor.xml` | A setting with a visitor id. See [What Cleverence Label learns](#what-cleverence-label-learns) |

## What happens on Print labels

Each **Print labels** action does three things:

1. It reads the selected records (`records`) and makes one row per label. A row is a list of
   values in the order of the design's fields.
2. It calls the shared action `action_open_rows` with the rows in the context.
3. It returns the action that `action_open_rows` gives back: Odoo opens that address in a new tab.

For example, the bin label action is six lines:

```python
rows = []
for loc in records:
    full = loc.complete_name or loc.name
    rows.append([loc.name or full, full, loc.barcode or full])
action = env.ref('cleverence_label_odoo_location_labels.action_open_rows') \
    .with_context(cl_kind='bin', cl_rows=rows).run()
```

To change what a label prints, change the row in its action. Keep the number and the order of
the values the same as the design's fields, which `action_kinds` lists.

## The shared actions

| Action | What it does | Context it reads |
|---|---|---|
| `action_kinds` | Returns the three kinds of label: their company fields, public design and field names | none |
| `action_open_rows` | Checks the print link, encodes the rows and returns the address to open | `cl_rows`, and either `cl_kind` or `cl_fields` with `cl_link` |
| `action_check_link` | Checks one pasted link. If the link is wrong, then it returns a notice that says why | `cl_kind`, `cl_which` (`print` or `edit`) |
| `action_edit_design` | Opens the design's edit link in the Cleverence Label designer | `cl_kind` |
| `action_check_links` | The **Check links** button on the settings form | none |

`action_open_rows` refuses more than 5000 rows: Cleverence Label opens up to 5000 labels at a time.

Another module can call `action_open_rows` with `cl_fields` and `cl_link` for a label of its own.
See [Add a label of your own](add-a-label.md).

## The print link

`action_open_rows` opens an address like this:

```text
https://label.cleverence.com/t/odoo-bin-location?source=odoo&vid=v_odoo_…#empty=blank&rows=location%09full_name%09barcode%0AA-01-01%09WH%2FStock%2FA-01-01%09A-01-01
```

| Part | Meaning |
|---|---|
| `/t/odoo-bin-location` | The label design. `/t/` opens the design in the Viewer, ready to print |
| `?source=odoo&vid=…` | For Cleverence Label's statistics. See [What Cleverence Label learns](#what-cleverence-label-learns) |
| `#pk=cl_lp_…` | The print key, only if the customer pasted a print link of their own design |
| `empty=blank` | If a value is empty, then the label prints it empty, not with the design's sample value |
| `rows=` | The rows: the field names first, then one line per label |

The rules for `rows=`:

- Values in one row are separated by `%09` (a tab). Rows are separated by `%0A` (a line break).
- The first row has the design's field names. A field name that the design does not have is
  ignored, and Cleverence Label shows a warning.
- Each value is percent-encoded as UTF-8. A `+` must be sent as `%2B`, or it becomes a space.
- A value can't hold a tab or a line break. The module replaces them with spaces.

Everything after `#` stays in the browser: the browser does not send it to any server. So the
record values and the key do not reach a server log. After Cleverence Label reads the values,
it removes them from the address bar.

The full format, with `#values=` for labels with a single barcode, is in the Cleverence Label docs:
[Print Link](https://www.cleverence.com/label/docs/data-and-printing/print-link).

## Use your own design

Without setup, each kind of label opens its free public design. To print a design of your own:

1. Sign up at <https://label.cleverence.com>.
2. Open the public design, for example <https://label.cleverence.com/t/odoo-product-label>, and
   make a copy. You can also make a new design: give it the same field names.
3. Change the design and click **Publish**.
4. Click **Embed**. Copy the **Print** link and the **Edit** link.
5. In Odoo, open **Inventory → Configuration → Cleverence Label**. Paste the two links for that
   kind of label and click **Check links**.

The print link holds a print key (`#pk=cl_lp_…`) for that one design. With the print key, every
computer can print the design without signing in to Cleverence Label. The edit link holds an
edit key (`#ek=cl_le_…`). The settings form hides the edit link like a password, because the
edit key lets anyone change the design.

The links are stored on the company, so each company of a multi-company database can have its
own designs.

For the customer's steps with screenshots, see
[Your own label and a label printer](https://www.cleverence.com/label/docs/integrations/odoo#your-own-label-and-a-label-printer) in the Odoo guide.
For the keys in the links, see [Share a label to print without signing in](https://www.cleverence.com/label/docs/data-and-printing/share-to-print)
and [Embedding the editor](https://www.cleverence.com/label/docs/editor/embedding-the-editor).

## Why a data module

A data module has no Python files. Odoo Online accepts data modules through **Apps → Import
Module** on every plan, including Standard. A module with Python needs Odoo.sh or an on-premise
server. This choice explains the rest of the design:

- **The settings are custom fields on the company** (`x_cl_…`, `state` = `manual`), the same kind
  of fields that Odoo Studio makes. A data module can't add Python fields. A model of its own
  would need access rules, and Odoo 20 names the access rules model differently from
  Odoo 17–19. Fields on the company need no access rules, so one zip installs on all four versions.
- **The code is server actions,** which run in `safe_eval`. Shared steps are server actions of
  their own, called with `.run()` and values in the context.

If your customers run Odoo.sh or on-premise only, then you can write the same thing as a regular
Python module. Keep the print link format the same.

## What Cleverence Label learns

The address carries `source=odoo` and `vid`, a visitor id. Cleverence Label uses them to count
how many labels are opened from Odoo.

- If the zip was downloaded from cleverence.com, then the download wrote the website visitor's
  id into `data/visitor.xml`.
- If the zip came from anywhere else, such as a build from this repository, then the id is made
  from the Odoo database's id (`database.uuid`): `v_odoo_` and the first 24 characters.

The id holds no personal data. The record values are after `#`, so they are not sent with it.
To send no id, remove the `vid` part from `action_open_rows` and `action_edit_design`.
