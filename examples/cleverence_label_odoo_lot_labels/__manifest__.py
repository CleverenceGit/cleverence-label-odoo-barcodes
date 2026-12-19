{
    "name": "Cleverence Label: Lot and Serial Number Labels (example)",
    "version": "1.0",
    "category": "Inventory",
    "summary": "Example: print lot and serial number labels from Odoo with Cleverence Label, on top of the Cleverence Label module",
    "description": """
An example of a label of your own. It adds Print labels (Cleverence Label) to the
Action menu of Inventory > Products > Lots/Serial Numbers and opens one label per
lot or serial number.

Copy this folder, rename it, and change the model, the fields and the link in
data/actions.xml. Data-only (no Python), so it imports on Odoo Online too.
""",
    "author": "Cleverence",
    "website": "https://github.com/CleverenceGit/cleverence-label-odoo-barcodes",
    "license": "LGPL-3",
    "depends": ["stock", "cleverence_label_odoo_location_labels"],
    "data": ["data/actions.xml"],
    "installable": True,
    "application": False,
}
