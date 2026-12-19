# Print from Odoo without a browser

The module opens Cleverence Label in a browser tab, and a person clicks **Print**. Read this page
if labels must print with no person at a screen. For example:

- the labels of a receipt print when someone clicks **Validate**;
- a scanner gun in the warehouse prints a bin label;
- a scheduled action prints the day's shipping labels.

For this, your Odoo server calls the Cleverence Label API, and PrintHub prints the label on the
label printer. PrintHub is a small Windows program that runs on a computer that the printer is connected to.

```mermaid
flowchart LR
    O["Odoo server<br/>your Python module"] -- "POST /api/v1/print<br/>printing key" --> L["Cleverence Label<br/>print job queue"]
    L --> H["PrintHub<br/>on a PC at the warehouse"]
    H --> P["Label printer"]
```

A server action can't do this: `safe_eval` has no HTTP client. So you need a module with
Python. A module with Python installs on Odoo.sh and on-premise, not on Odoo Online.

## What you need

- A Cleverence Label account on the Professional plan or higher. Printing through the API to a
  printer needs that plan.
- PrintHub installed on a computer that reaches the printer, and the printer added in
  Cleverence Label. See [PrintHub](https://www.cleverence.com/label/docs/printhub/overview).
- A printing key: in Cleverence Label, open **Settings → API Keys** and click
  **Create printing key**. Keep the printing key on the Odoo server, for example in a system
  parameter, and never in the browser.
- The printer's `code`, as `GET /api/v1/printers` lists it.

## The call

```http
POST https://label.cleverence.com/api/v1/print
Authorization: Bearer cl_live_…
Content-Type: application/json

{
  "printer": "columbus-dock",
  "designName": "Odoo Receipt Label",
  "rows": [
    { "id": "WH/IN/00042-1", "data": { "name": "Ceramic Mug", "sku": "MUG-1", "barcode": "4006381333931", "lot": "LOT42", "count": "1 of 3", "reference": "P00017", "date": "2026-12-19" } }
  ]
}
```

The answer is `202 Accepted` with a print job for each row. Each call makes new print jobs. If
your code can retry a call, then send an `Idempotency-Key` header, so that a retry doesn't print
the same labels twice.

On a printer, a field that you leave out prints blank, and an empty barcode is refused with
`400 BARCODE_VALUE_REQUIRED`. One call takes up to 50 rows.

The full reference: [Print to a printer](https://www.cleverence.com/label/docs/api/print-to-a-printer)
and [The print call](https://www.cleverence.com/label/docs/api/print-call).

## A starting point in Python

This sketch prints the receipt labels when a receipt is validated. It is not part of this
repository's tested code. Adapt it to your module and test it with a real printer.

```python
import uuid
import requests
from odoo import models

API = 'https://label.cleverence.com/api/v1/print'


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    def button_validate(self):
        res = super().button_validate()
        for picking in self.filtered(lambda p: p.picking_type_code == 'incoming' and p.state == 'done'):
            picking._cl_print_receipt_labels()
        return res

    def _cl_print_receipt_labels(self):
        params = self.env['ir.config_parameter'].sudo()
        key = params.search([('key', '=', 'mycompany.cl_printing_key')], limit=1).value  # cl_live_…; Odoo 20 has no get_param
        printer = params.search([('key', '=', 'mycompany.cl_receipt_printer')], limit=1).value  # the printer's code
        if not key or not printer:
            return
        rows = []
        for ml in self.move_line_ids.filtered(lambda l: l.quantity > 0):
            p = ml.product_id
            rows.append({
                'id': f'{self.name}-{ml.id}',
                'data': {
                    'name': p.with_context(display_default_code=False).display_name,
                    'sku': p.default_code or '',
                    'barcode': p.barcode or p.default_code or '',
                    'lot': ml.lot_id.name or '',
                    'count': f'{ml.quantity:g} {(ml["product_uom_id"] if "product_uom_id" in ml else ml["uom_id"]).name}',  # uom_id on Odoo 20
                    'reference': self.origin or self.name,
                    'date': str(self.date_done)[:10],
                },
            })
        for start in range(0, len(rows), 50):  # up to 50 rows per call
            r = requests.post(API, timeout=30, headers={
                'Authorization': f'Bearer {key}',
                'Idempotency-Key': str(uuid.uuid5(uuid.NAMESPACE_URL, f'{self.id}-{start}')),
            }, json={'printer': printer, 'designName': 'Odoo Receipt Label', 'rows': rows[start:start + 50]})
            if r.status_code >= 400:
                # The receipt is already validated: tell the people on it instead of raising an error.
                self.message_post(body=f'Cleverence Label did not print the labels: {r.text[:300]}')
```

`designName` is the design's name in your Cleverence Label account. So copy the public design
**Odoo Receipt Label** into your account first, or use the name of your own design.

To print from a page in the browser instead, with a person who clicks a button, keep the
data module: it needs no key and no Python.
