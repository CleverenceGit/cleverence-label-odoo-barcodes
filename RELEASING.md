# Releasing a new version

This repository is the only source of the module. The zip that customers download from
<https://www.cleverence.com/label/odoo> is built from it.

1. Raise `version` in `cleverence_label_odoo_location_labels/__manifest__.py`.
2. Run the tests on Odoo 17, 18, 19 and 20 (see [Test](README.md#test)). All checks must pass.
3. Build the zip: `python build-zip.py`. The build keeps `data/visitor.xml` uncompressed,
   because the website's download writes the visitor id into that file. Don't change the
   file's placeholder or the folder names inside the zip.
4. In the website repository, copy the zip to `public/downloads/odoo/base/` and set the same
   version in `lib/odooModule.ts`. Then deploy the website.
5. Tag the commit here, for example `git tag v3.1`, and push the tag.

Never rename the module's technical name, `cleverence_label_odoo_location_labels`. If you rename
it, then Odoo treats the new name as a different module, and existing installs can't upgrade.
Never rename the field names of the public designs either: installed modules send those names.
