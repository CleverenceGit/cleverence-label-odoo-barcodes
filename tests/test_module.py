"""
Imports the module zip into local Odoo 17, 18, 19 and 20 the way a customer does (Apps > Import
Module, the base.import.module wizard), then checks it:

  - the module installs, with its actions, settings fields, form and menu;
  - bin, product and receipt labels open the right design with the right rows;
  - Check links accepts a right link and refuses one without a key;
  - a pasted print link keeps its key and the rows follow it;
  - the example lot labels module (if its zip is built) opens its own design through
    cl_fields and cl_link.

  python build-zip.py
  python build-zip.py examples/cleverence_label_odoo_lot_labels
  python tests/test_module.py [17 18 19 20]
"""
import base64
import sys
import time
import urllib.parse
import xmlrpc.client

import os
ZIP = os.environ.get('MODULE_ZIP', 'cleverence_label_odoo_location_labels.zip')
# The example module (python build-zip.py examples/cleverence_label_odoo_lot_labels); skipped when absent.
EXAMPLE_ZIP = os.environ.get('EXAMPLE_ZIP', 'cleverence_label_odoo_lot_labels.zip')
# The visitor id the zip carries, when it came from the website's download (MODULE_VID).
EXPECT_VID = os.environ.get('MODULE_VID')
MODULE = 'cleverence_label_odoo_location_labels'
PUBLIC = 'https://label.cleverence.com/t/odoo-bin-location'
KEY = 'cl_lp_' + 'A' * 43


def wait_up(url, timeout=600):
    end = time.time() + timeout
    while time.time() < end:
        try:
            xmlrpc.client.ServerProxy(f'{url}/xmlrpc/2/common').version()
            return True
        except Exception:
            time.sleep(5)
    return False


def check(version):
    url = f'http://localhost:80{version}'
    db = f'test{version}'
    out = []
    ok = lambda cond, what: out.append(('PASS' if cond else 'FAIL') + '  ' + what) or cond
    if not wait_up(url):
        return [f'FAIL  Odoo {version} did not start at {url}']
    common = xmlrpc.client.ServerProxy(f'{url}/xmlrpc/2/common')
    out.append(f'      Odoo {common.version()["server_version"]}')
    uid = None
    end = time.time() + 600
    while not uid and time.time() < end:  # the first start installs Inventory first
        try:
            uid = common.authenticate(db, 'admin', 'admin', {})
        except Exception:
            time.sleep(5)
    if not ok(bool(uid), 'signed in as admin'):
        return out
    m = xmlrpc.client.ServerProxy(f'{url}/xmlrpc/2/object', allow_none=True)
    x = lambda model, method, *args, **kw: m.execute_kw(db, uid, 'admin', model, method, list(args), kw)

    # Storage locations and a few bins.
    settings = x('res.config.settings', 'create', {'group_stock_multi_locations': True})
    x('res.config.settings', 'execute', [settings])
    stock = x('stock.warehouse', 'search_read', [], fields=['lot_stock_id'], limit=1)[0]['lot_stock_id'][0]
    bins = x('stock.location', 'search', [('location_id', '=', stock), ('name', 'in', ['A-01-01', 'A-01-02', 'A-01-03', 'Ü-Ø 9'])])
    if not bins:
        bins = [x('stock.location', 'create', {'name': f'A-01-0{i}', 'location_id': stock, 'usage': 'internal', 'barcode': f'TESTBINA010{i}'}) for i in range(1, 4)]
        bins.append(x('stock.location', 'create', {'name': 'Ü-Ø 9', 'location_id': stock, 'usage': 'internal'}))
    if not x('stock.location', 'search', [('id', 'in', bins), ('name', '=', 'Ü-Ø 9')]):
        bins.append(x('stock.location', 'create', {'name': 'Ü-Ø 9', 'location_id': stock, 'usage': 'internal'}))

    # Import the zip as a customer does.
    with open(ZIP, 'rb') as f:
        data = base64.b64encode(f.read()).decode()
    wizard = x('base.import.module', 'create', {'module_file': data})
    try:
        x('base.import.module', 'import_module', [wizard])
    except xmlrpc.client.Fault as e:
        ok(False, 'module imports: ' + e.faultString.strip().splitlines()[-1][:300])
        return out
    mod = x('ir.module.module', 'search_read', [('name', '=', MODULE)], fields=['state', 'latest_version'])
    ok(bool(mod) and mod[0]['state'] == 'installed', f'module installed ({mod[0]["latest_version"] if mod else "-"})')

    found = x('ir.actions.server', 'search_read', [('name', 'ilike', 'Cleverence')], fields=['name', 'binding_model_id', 'model_name'])
    acts = {a['name']: a for a in found if not a['binding_model_id']}
    printers = {a['model_name']: a for a in found if a['binding_model_id'] and a['name'] == 'Print labels (Cleverence Label)'}
    for model in ['stock.location', 'product.template', 'product.product', 'stock.picking']:
        ok(model in printers, f'Print labels is in the Action menu of {model}')
    if len(printers) < 4:
        return out
    acts['Print labels (Cleverence Label)'] = printers['stock.location']
    ok(len(x('ir.model.fields', 'search', [('model', '=', 'res.company'), ('name', 'like', 'x_cl_%_link')])) == 6, 'six link fields on the company')
    ok(len(x('ir.ui.menu', 'search', [('name', '=', 'Cleverence Label')])) == 1, 'menu Inventory > Configuration > Cleverence Label')

    run = lambda name, ctx: x('ir.actions.server', 'run', [acts[name]['id']], context=ctx)
    loc_ctx = {'active_model': 'stock.location', 'active_ids': bins, 'active_id': bins[0]}
    company = x('res.users', 'read', [uid], fields=['company_id'])[0]['company_id'][0]
    co_ctx = {'active_model': 'res.company', 'active_ids': [company], 'active_id': company}

    x('res.company', 'write', [company], {'x_cl_print_link': False, 'x_cl_edit_link': False})
    res = run('Print labels (Cleverence Label)', loc_ctx)
    url_ = (res or {}).get('url', '')
    rows = urllib.parse.unquote(url_.split('rows=')[1]).split('\n') if 'rows=' in url_ else []
    ok(url_.startswith(PUBLIC + '?source=odoo&vid=') and '#empty=blank&rows=' in url_, 'Print labels opens the public design')
    ok(len(rows) == len(bins) + 1 and rows[0] == 'location\tfull_name\tbarcode', f'one row per location ({len(rows) - 1} of {len(bins)}), header right')
    ok(any('Ü-Ø 9' in r for r in rows), 'non-ASCII location name survives')
    vid = urllib.parse.parse_qs(urllib.parse.urlsplit(url_).query).get('vid', [''])[0]
    if EXPECT_VID:
        ok(vid == EXPECT_VID, f'vid from the download reaches Label ({vid})')
    else:
        ok(vid.startswith('v_odoo_') and len(vid) > 10, f'vid made from the database id when the zip has none ({vid})')
    ok('source=odoo' in url_.split('#')[0], 'source=odoo in the query')

    x('res.company', 'write', [company], {'x_cl_print_link': 'https://label.cleverence.com/t/abc123'})
    note = run('Cleverence Label: check links', co_ctx)
    ok(note and note.get('params', {}).get('type') == 'warning', 'Check links refuses a link without a print key')

    x('res.company', 'write', [company], {'x_cl_print_link': f'https://label.cleverence.com/t/abc123#pk={KEY}', 'x_cl_edit_link': f'https://label.cleverence.com/d/abc123#ek=cl_le_{"B" * 43}'})
    note = run('Cleverence Label: check links', co_ctx)
    ok(note and note.get('params', {}).get('type') == 'success', 'Check links accepts right links')
    res = run('Print labels (Cleverence Label)', loc_ctx)
    u = (res or {}).get('url', '')
    ok(u.startswith('https://label.cleverence.com/t/abc123?source=odoo&vid=') and f'#pk={KEY}&empty=blank&rows=' in u, 'Print labels keeps the key and adds the rows')
    res = run('Edit label design (Cleverence Label)', co_ctx)
    ok((res or {}).get('url', '').startswith('https://label.cleverence.com/d/abc123?source=odoo&vid=') and '#ek=cl_le_' in res.get('url', ''), 'Edit label design opens the edit link, with source and vid')
    x('res.company', 'write', [company], {'x_cl_print_link': False, 'x_cl_edit_link': False})

    def rows_of(res):
        u = (res or {}).get('url', '')
        return u, (urllib.parse.unquote(u.split('rows=')[1]).split('\n') if 'rows=' in u else [])
    run_on = lambda model, ids: x('ir.actions.server', 'run', [printers[model]['id']], context={'active_model': model, 'active_ids': ids, 'active_id': ids[0]})
    xid = lambda name: x('ir.model.data', 'search_read', [('module', '=', name.split('.')[0]), ('name', '=', name.split('.')[1])], fields=['res_id'])[0]['res_id']

    # Product labels: a product without variants and one with two. Names are unique per run:
    # the test databases keep earlier runs' records.
    tag = str(int(time.time()))[-6:]
    size = x('product.attribute', 'create', {'name': f'CL test size {tag}', 'value_ids': [(0, 0, {'name': 'S'}), (0, 0, {'name': 'M'})]})
    values = x('product.attribute.value', 'search', [('attribute_id', '=', size)])
    plain = x('product.template', 'create', {'name': 'CL Test Mug', 'default_code': 'MUG-1', 'barcode': f'CLMUG{version}{tag}', 'list_price': 12.5})
    shirt = x('product.template', 'create', {'name': 'CL Test Shirt', 'default_code': 'SHIRT', 'list_price': 20,
                                             'attribute_line_ids': [(0, 0, {'attribute_id': size, 'value_ids': [(6, 0, values)]})]})
    shirts = x('product.product', 'search', [('product_tmpl_id', '=', shirt)])
    try:
        run_on('product.template', [plain, shirt])
        ok(False, 'variants without a barcode or internal reference are refused')
    except xmlrpc.client.Fault as e:
        ok('no barcode and no internal reference' in e.faultString and 'CL Test Shirt (' in e.faultString, 'variants without a barcode or internal reference are refused, by name')
    for i, v in enumerate(shirts):
        x('product.product', 'write', [v], {'default_code': f'SHIRT-{tag}-{i}'})
    u, rows = rows_of(run_on('product.template', [plain, shirt]))
    ok(u.startswith('https://label.cleverence.com/t/odoo-product-label?source=odoo&vid='), 'product labels open the public product design')
    ok('empty=blank&rows=' in u, 'empty values print empty (empty=blank)')
    ok(len(rows) == 4 and rows[0] == 'name\tsku\tbarcode\tprice', f'one row per variant ({len(rows) - 1} of 3), header right')
    ok(any(r.startswith('CL Test Mug\tMUG-1\tCLMUG') and r.endswith('\t12.50') for r in rows), 'product row: name, sku, barcode, price')
    ok(sum(1 for r in rows if r.startswith('CL Test Shirt (')) == 2, 'each variant has its own row with its values')
    variant = x('product.product', 'search', [('product_tmpl_id', '=', plain)])
    u, rows = rows_of(run_on('product.product', variant))
    ok(len(rows) == 2, 'product variants list prints one row per variant')

    # Receipt labels: 3 units (one label each) and 2.5 kg (one label).
    wh = x('stock.warehouse', 'search_read', [], fields=['in_type_id', 'lot_stock_id'], limit=1)[0]
    supplier = xid('stock.stock_location_suppliers')
    unit, kg = xid('uom.product_uom_unit'), xid('uom.product_uom_kgm')
    flour = x('product.template', 'create', {'name': 'CL Test Flour', 'default_code': 'FLOUR', 'uom_id': kg, 'uom_po_id': kg} if version in ('17', '18') else {'name': 'CL Test Flour', 'default_code': 'FLOUR', 'uom_id': kg})
    mug = variant[0]
    flour_p = x('product.product', 'search', [('product_tmpl_id', '=', flour)])[0]
    move = lambda p, q, uom: (0, 0, ({} if int(version) >= 19 else {'name': 'CL test'}) | {'product_id': p, 'product_uom_qty': q, ('uom_id' if int(version) >= 20 else 'product_uom'): uom, 'location_id': supplier, 'location_dest_id': wh['lot_stock_id'][0]})
    picking = x('stock.picking', 'create', {'picking_type_id': wh['in_type_id'][0], 'location_id': supplier, 'location_dest_id': wh['lot_stock_id'][0],
                                             'origin': 'P-CLTEST', 'move_ids': [move(mug, 3, unit), move(flour_p, 2.5, kg)]})
    x('stock.picking', 'action_confirm', [picking])
    lines = x('stock.move.line', 'search', [('picking_id', '=', picking), ('product_id', '=', mug)])
    if lines:
        x('stock.move.line', 'write', lines, {'lot_name': 'LOT42'})
    u, rows = rows_of(run_on('stock.picking', [picking]))
    ok(u.startswith('https://label.cleverence.com/t/odoo-receipt-label?source=odoo&vid='), 'receipt labels open the public receipt design')
    ok(rows[:1] == ['name\tsku\tbarcode\tlot\tcount\treference\tdate'], 'receipt header right')
    mugs = [r for r in rows if r.startswith('CL Test Mug')]
    ok(len(mugs) == 3 and mugs[0].split('\t')[4] == '1 of 3' and mugs[2].split('\t')[4] == '3 of 3', f'one label per unit counted in Units ({len(mugs)} of 3)')
    ok(bool(mugs) and mugs[0].split('\t')[3] == 'LOT42' and mugs[0].split('\t')[5] == 'P-CLTEST', 'lot and the purchase order reference on the label')
    flours = [r for r in rows if r.startswith('CL Test Flour')]
    ok(len(flours) == 1 and flours[0].split('\t')[4] == '2.5 kg', f'one label for a quantity in kg ({flours[0].split(chr(9))[4] if flours else "-"})')

    # A draft receipt has no detailed operations yet: the labels come from its moves.
    draft = x('stock.picking', 'create', {'picking_type_id': wh['in_type_id'][0], 'location_id': supplier, 'location_dest_id': wh['lot_stock_id'][0],
                                           'origin': 'P-CLDRAFT', 'move_ids': [move(mug, 2, unit), move(flour_p, 1.5, kg)]})
    u, rows = rows_of(run_on('stock.picking', [draft]))
    ok(len([r for r in rows if r.startswith('CL Test Mug')]) == 2 and any(r.startswith('CL Test Flour') and r.split('\t')[4] == '1.5 kg' for r in rows), f'a draft receipt prints from its moves ({len(rows) - 1} labels)')

    # Own design for products: the key stays and the rows follow.
    x('res.company', 'write', [company], {'x_cl_product_print_link': f'https://label.cleverence.com/t/prod123#pk={KEY}'})
    u, rows = rows_of(run_on('product.template', [plain]))
    ok(u.startswith('https://label.cleverence.com/t/prod123?source=odoo&vid=') and f'#pk={KEY}&empty=blank&rows=' in u, 'product labels use the pasted product print link')
    x('res.company', 'write', [company], {'x_cl_receipt_print_link': 'https://label.cleverence.com/t/abc'})
    res = run_on('stock.picking', [picking])
    ok((res or {}).get('params', {}).get('type') == 'warning', 'a receipt print link without a key is refused with a notice')
    x('res.company', 'write', [company], {'x_cl_product_print_link': False, 'x_cl_receipt_print_link': False})

    # A label of another module: the example lot labels (examples/), on cl_fields and cl_link.
    if os.path.exists(EXAMPLE_ZIP):
        with open(EXAMPLE_ZIP, 'rb') as f:
            wizard = x('base.import.module', 'create', {'module_file': base64.b64encode(f.read()).decode()})
        try:
            x('base.import.module', 'import_module', [wizard])
        except xmlrpc.client.Fault as e:
            ok(False, 'example module imports: ' + e.faultString.strip().splitlines()[-1][:300])
            return out
        ex = x('ir.module.module', 'search_read', [('name', '=', 'cleverence_label_odoo_lot_labels')], fields=['state'])
        ok(bool(ex) and ex[0]['state'] == 'installed', 'example lot labels module installed')
        lot = x('stock.lot', 'create', {'name': f'SN-{tag}', 'product_id': mug, 'company_id': company})
        found = x('ir.actions.server', 'search_read', [('name', '=', 'Print labels (Cleverence Label)'), ('model_name', '=', 'stock.lot')], fields=['id'])
        ok(len(found) == 1, 'Print labels is in the Action menu of lots and serial numbers')
        if found:
            res = x('ir.actions.server', 'run', [found[0]['id']], context={'active_model': 'stock.lot', 'active_ids': [lot], 'active_id': lot})
            u, rows = rows_of(res)
            ok(u.startswith('https://label.cleverence.com/t/odoo-bin-location?source=odoo&vid=') and '#empty=blank&rows=' in u, 'lot labels open the design of cl_link')
            ok(rows == ['location\tfull_name\tbarcode', f'SN-{tag}\tCL Test Mug\tSN-{tag}'], f'lot rows follow cl_fields ({rows})')
        try:
            run('Cleverence Label: open rows', {'cl_fields': ['a'], 'cl_link': 'https://example.com/t/x', 'cl_rows': [['1']]})
            ok(False, 'a cl_link that is not a Cleverence Label print link is refused')
        except xmlrpc.client.Fault as e:
            ok('no Cleverence Label print link' in e.faultString, 'a cl_link that is not a Cleverence Label print link is refused')
        own = run('Cleverence Label: open rows', {'cl_fields': ['sku'], 'cl_link': f'https://label.cleverence.com/t/own1#pk={KEY}', 'cl_rows': [['A+B']]})
        ok((own or {}).get('url', '').startswith('https://label.cleverence.com/t/own1?source=odoo&vid=') and own['url'].endswith(f'#pk={KEY}&empty=blank&rows=sku%0AA%2BB'), 'cl_link keeps its key; values are percent-encoded')
    return out


if __name__ == '__main__':
    versions = sys.argv[1:] or ['17', '18', '19', '20']
    failed = False
    for v in versions:
        print(f'== Odoo {v}')
        for line in check(v):
            print(line)
            failed |= line.startswith('FAIL')
    sys.exit(1 if failed else 0)
