# Cleverence Label for Odoo

Print bin, product, receipt and lot labels from Odoo Inventory with
[Cleverence Label](https://www.cleverence.com/label/odoo), on office printers or on label printers
such as Zebra and Honeywell.

This repository has the full source of the free Odoo module, an example module that you can
copy, and the tests. Read it if you are an Odoo partner or developer and want to know exactly
what the module does before you install it, change it, or build your own integration.

- **Odoo 17, 18, 19 and 20.** Odoo Online, Odoo.sh and on-premise.
- **No Python.** It is a data module (XML only), so it installs on every Odoo Online plan
  through **Apps → Import Module**.
- **No account needed to start.** Each kind of label opens a free public design.
- **License:** LGPL-3, the same as Odoo Community.

## How it works

```mermaid
flowchart LR
    A["Odoo list<br/>select records<br/>Action → Print labels"] --> B["Server action<br/>builds one row per label"]
    B --> C["Browser opens<br/>label.cleverence.com/t/&lt;design&gt;#rows=…"]
    C --> D["Cleverence Label<br/>fills the design, one label per row"]
    D --> E["Office printer<br/>(browser print dialog)"]
    D --> F["Label printer<br/>(through PrintHub)"]
```

1. A person selects records in an Odoo list, such as ten bins, and clicks **Action → Print labels
   (Cleverence Label)**.
2. A server action reads the records and makes one row of values per label.
3. Odoo opens Cleverence Label in a new browser tab. The rows travel in the address after `#`,
   so the browser does not send them to any server.
4. Cleverence Label puts each row into the label design. The person checks the labels and
   clicks **Print**.

The whole module is about 400 lines of XML:
[`ir_actions_server.xml`](cleverence_label_odoo_location_labels/data/ir_actions_server.xml)
holds all the logic. [How it works](docs/how-it-works.md) explains each part.

## Choose your path

| You want to | Read |
|---|---|
| Install the module for a customer as it is | [Install](#install) below |
| Print labels for another Odoo model: lots, packages, sales orders, manufacturing orders | [Add a label of your own](docs/add-a-label.md): about ten lines of XML, with a working example in [`examples/`](examples/cleverence_label_odoo_lot_labels) |
| Change what an existing label prints | [How it works](docs/how-it-works.md), then edit the server action of that label |
| Use your own label design | [Use your own design](docs/how-it-works.md#use-your-own-design) |
| Print without a browser tab, for example when a receipt is validated | [Print from Odoo without a browser](docs/print-without-a-browser.md): a Python module that calls the Cleverence Label API |
| Write your integration from scratch | [The print link format](docs/how-it-works.md#the-print-link) and the [Cleverence Label API](https://www.cleverence.com/label/docs/api/overview) |

## What the module prints

| Odoo menu | One label per | Free public design | Design fields |
|---|---|---|---|
| Inventory → Configuration → Locations | location | `odoo-bin-location` (4×2 in) | `location`, `full_name`, `barcode` |
| Inventory → Products → Products, and Product Variants | product variant | `odoo-product-label` (2×1 in) | `name`, `sku`, `barcode`, `price` |
| Inventory → Receipts (any transfer) | unit received, if the quantity is in Units; otherwise one label per line | `odoo-receipt-label` (2×1 in) | `name`, `sku`, `barcode`, `lot`, `count`, `reference`, `date` |

The example module in [`examples/cleverence_label_odoo_lot_labels`](examples/cleverence_label_odoo_lot_labels)
adds one more: Inventory → Products → Lots/Serial Numbers, one label per lot or serial number.

The three designs are in [`designs/`](designs) as JSON, so you can see their fields and sizes.

## Install

1. Build the zip: `python build-zip.py`. You can also download the same module, ready to
   install, from <https://www.cleverence.com/label/odoo>.
2. In Odoo, open **Settings** and click **Activate the developer mode**.
3. Open **Apps → Import Module**, choose the zip and click **Install**.
4. For bin labels: open **Inventory → Configuration → Settings** and turn on **Storage Locations**.
5. Open **Inventory → Configuration → Locations**, select some locations and click
   **Action → Print labels (Cleverence Label)**.

To install the example module, first install the main module. Then build the example with
`python build-zip.py examples/cleverence_label_odoo_lot_labels` and import that zip the same way.

The customer-facing guide, with screenshots, is at
<https://www.cleverence.com/label/docs/integrations/odoo>.

## Test

You need Docker and Python 3. The test imports the zips into Odoo 17, 18, 19 and 20 the same way
a customer does, then runs about 40 checks on each version. The Odoo images are the free
Community edition from Docker Hub.

```sh
docker compose -f tests/docker-compose.yml up -d      # Odoo 17/18/19/20 on ports 8017 to 8020
python build-zip.py
python build-zip.py examples/cleverence_label_odoo_lot_labels
python tests/test_module.py 17 18 19 20
docker compose -f tests/docker-compose.yml down -v
```

The first start installs Inventory and takes a few minutes. Each local Odoo has a database
`test17`, `test18`, `test19` or `test20` and the user `admin` with the password `admin`. Use them only for
local tests.

## Cleverence Label docs

The docs on the Cleverence Label website, for the parts outside Odoo:

- [Odoo guide for customers](https://www.cleverence.com/label/docs/integrations/odoo): install, print, use your own design, with screenshots
- [Quick start: your first label](https://www.cleverence.com/label/docs/getting-started/quick-start)
- [Data fields](https://www.cleverence.com/label/docs/data-and-printing/variable-fields): the fields that the module fills
- [Barcodes](https://www.cleverence.com/label/docs/editor/barcodes)
- [Share a label to print without signing in](https://www.cleverence.com/label/docs/data-and-printing/share-to-print): the print link and the edit link that the module stores
- [Print link](https://www.cleverence.com/label/docs/data-and-printing/print-link): the address format that the module builds
- [Embedding the editor](https://www.cleverence.com/label/docs/editor/embedding-the-editor): what the edit link opens
- [PrintHub](https://www.cleverence.com/label/docs/printhub/overview): printing on label printers
- [API overview](https://www.cleverence.com/label/docs/api/overview): printing from a server, without a browser
- [Software partners](https://www.cleverence.com/label/docs/companies/software-partners): if you build label printing into your own product

## Questions and changes

- Open an issue in this repository for a bug or a question about the code.
- Send a pull request if you fixed something or added a label that other Odoo users would want.
- For your account, plans and printers, write to Cleverence Label support from
  <https://www.cleverence.com/label>.

If you build an integration for your customers, see the
[software partners page](https://www.cleverence.com/label/docs/companies/software-partners).
