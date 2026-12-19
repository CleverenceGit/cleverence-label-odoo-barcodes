"""Builds a module zip for Odoo's Apps > Import Module.

  python build-zip.py                                                   -> cleverence_label_odoo_location_labels.zip
  python build-zip.py examples/cleverence_label_odoo_lot_labels         -> cleverence_label_odoo_lot_labels.zip
"""
import os, sys, zipfile
src = (sys.argv[1] if len(sys.argv) > 1 else 'cleverence_label_odoo_location_labels').rstrip('/\\')
name = os.path.basename(src)
out = name + '.zip'
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
    for d, _, fs in os.walk(src):
        for f in sorted(fs):
            if f.endswith('.pyc'):
                continue
            p = os.path.join(d, f)
            arc = name + '/' + os.path.relpath(p, src).replace(os.sep, '/')
            # visitor.xml stays uncompressed: Cleverence Label's website download writes a visitor id into it.
            stored = f == 'visitor.xml'
            z.write(p, arc, compress_type=zipfile.ZIP_STORED if stored else zipfile.ZIP_DEFLATED)
print(out, zipfile.ZipFile(out).namelist())
