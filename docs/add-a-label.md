# Add a label of your own

Read this page if you need labels for an Odoo model that the module doesn't cover, such as lots,
packages, sales orders or manufacturing orders. You write a small module of your own that
depends on the Cleverence Label module. Your module makes the rows. The Cleverence Label module
checks the link, encodes the rows and opens Cleverence Label.

A working example is in
[`examples/cleverence_label_odoo_lot_labels`](../examples/cleverence_label_odoo_lot_labels).
It adds **Print labels (Cleverence Label)** to **Inventory → Products → Lots/Serial Numbers**.
The tests check it on Odoo 17, 18, 19 and 20.

## The whole action

```xml
<record id="action_print_lot_labels" model="ir.actions.server">
    <field name="name">Print labels (Cleverence Label)</field>
    <field name="model_id" ref="stock.model_stock_lot"/>
    <field name="binding_model_id" ref="stock.model_stock_lot"/>
    <field name="binding_view_types">list,form</field>
    <field name="state">code</field>
    <field name="code"><![CDATA[
link = 'https://label.cleverence.com/t/odoo-bin-location'
fields = ['location', 'full_name', 'barcode']
rows = []
for lot in records:
    product = lot.product_id.with_context(display_default_code=False).display_name or ''
    rows.append([lot.name, product, lot.name])
action = env.ref('cleverence_label_odoo_location_labels.action_open_rows') \
    .with_context(cl_fields=fields, cl_link=link, cl_rows=rows).run()
]]></field>
</record>
```

`binding_model_id` puts the action in the **Action** menu of that model's list and form.

## Make it yours

1. **Copy the example folder** and rename it, for example `mycompany_label_sale_orders`. Change
   the name in `__manifest__.py`. Keep `cleverence_label_odoo_location_labels` in `depends`.
2. **Make the label design** in Cleverence Label. Give it one data field for each value you
   send, such as `order`, `customer` and `barcode`. Click **Publish**. See
   [Quick start](https://www.cleverence.com/label/docs/getting-started/quick-start), [Data fields](https://www.cleverence.com/label/docs/data-and-printing/variable-fields)
   and [Barcodes](https://www.cleverence.com/label/docs/editor/barcodes).
3. **Copy the design's print link:** click **Embed** and copy the **Print** link. Put the print
   link in `link`. If the design is public, then the address without `#pk=…` is enough. See
   [Share a label to print without signing in](https://www.cleverence.com/label/docs/data-and-printing/share-to-print).
4. **Change the model:** set `model_id` and `binding_model_id` to your model, such as
   `sale.model_sale_order`. Add the model's module to `depends` in `__manifest__.py`, such as `sale`.
5. **Change the fields and the rows:** `fields` lists the design's field names. Each row lists
   the values in the same order.
6. **Build and install:** `python build-zip.py path/to/your_module`, then **Apps → Import Module**.

To print several labels for one record, add several rows for that record. The receipt action
in the main module does this: it adds one row per unit received.

## What `action_open_rows` takes

It builds a print link in the format described in [Print link](https://www.cleverence.com/label/docs/data-and-printing/print-link).


| Context key | Value |
|---|---|
| `cl_fields` | The design's field names, a list of strings |
| `cl_link` | The design's print link, `https://label.cleverence.com/t/<design>`, with `#pk=cl_lp_…` if the design is not public |
| `cl_rows` | The labels: a list of rows, each row a list of values in the order of `cl_fields`. Values can be any type: the action turns them into text |

What `action_open_rows` does:

- If `cl_link` is not a `https://label.cleverence.com/t/…` address, then it raises an error that
  asks for the print link.
- If `cl_rows` is empty, then it raises "There is nothing to print for the selected records."
- If there are more than 5000 rows, then it raises an error that asks to select fewer records.
- Otherwise, it returns an action that opens Cleverence Label in a new tab, with `empty=blank`.
  So an empty value prints empty.

`cl_fields` and `cl_link` need version 3.1 of the module or later.

## Let the customer paste the link

The example keeps the link in the code. That works if you ship one design to every customer. If
each customer has a design of their own, then keep the link where an administrator can change
it. Two ways work in a data module:

- **A system parameter.** An administrator sets it in **Settings → Technical → System
  Parameters** (developer mode). Read it with
  `env['ir.config_parameter'].sudo().search([('key', '=', 'mycompany.lot_label_link')], limit=1).value`.
  Odoo 20 has no `get_param`, so use `search`: it works on Odoo 17 to 20.
- **A custom field on the company,** as the main module does. Look at `settings_model.xml` and
  `settings_views.xml` for fields with `state` = `manual` and the form that shows them.

## Tips

- **Barcodes can't be empty on a label printer.** If a record has no value for the barcode, then
  raise a `UserError` that names the record, as the product action does. Don't send a row
  with an empty barcode.
- **Names without the internal reference:** use `.with_context(display_default_code=False).display_name`.
- **Model and field names differ between Odoo versions.** For example, packages are
  `stock.quant.package` in Odoo 17 and 18 but `stock.package` in Odoo 19. The unit of a stock
  move is `product_uom` in Odoo 17 to 19 but `uom_id` in Odoo 20. In a server action, test for a
  field with `'uom_id' in record` and read it with `record['uom_id']`, as the receipt action does.
  Test on every version that your customers run.
- **Test with the tests in this repository.** Copy the example block at the end of
  `tests/test_module.py` and change it for your model.
