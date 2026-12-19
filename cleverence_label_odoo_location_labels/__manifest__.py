{
    "name": "Cleverence Label: Bin, Product and Receipt Labels",
    "version": "3.1",
    "category": "Inventory",
    "summary": "Print bin location, product and receipt labels with barcodes from Inventory with Cleverence Label: office or label printers",
    "description": """
Data-only module (no Python). Import it with Apps > Import Module (developer mode).
Needs Odoo 17 or later.

Print labels (Cleverence Label) in the Action menu opens the selected records in
Cleverence Label, which prints them on a label printer (through PrintHub) or an
office printer:

- Inventory > Configuration > Locations: one bin label per location.
- Inventory > Products: one product label per variant (name, SKU, barcode, price).
- Inventory > Receipts: one label per unit received, with its lot or serial number.

Each kind works at once with a free public design. To use a design of your own,
paste its print link and edit link from Cleverence Label (open the design,
Embed > Print and Embed > Edit) in Inventory > Configuration > Cleverence Label.
Each link holds a key for that one design, so every computer prints it without
signing in.
""",
    "author": "Cleverence",
    "website": "https://cleverence.com/label",
    "license": "LGPL-3",
    "depends": ["stock"],
    "data": [
        "data/settings_model.xml",
        "data/ir_actions_server.xml",
        "data/settings_views.xml",
        "data/visitor.xml",
    ],
    "installable": True,
    "application": False,
}
