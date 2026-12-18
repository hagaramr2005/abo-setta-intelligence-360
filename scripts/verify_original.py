"""Independently reconcile the supplied December 10 backup with a running local instance.
No record-level information or credentials are written to the verification output.
Run: python -m scripts.verify_original --source data/abosetta_project.zip
"""
import argparse, csv, hashlib, io, json, sqlite3
from decimal import Decimal
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import urlencode
from zipfile import ZipFile

PAGES = ('executive','sales','finance','customers','suppliers','inventory','forecast','actions','quality','etl','warehouse','reports')
INTENTS = ('performance','sales','customers','suppliers','inventory','priorities','quality','forecast')
FINGERPRINT = '9ea8a337bd8f20019432a0a2e203de26a62401b6a2bf80ad89fb8e7753239768'

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def amount(value):
    return Decimal(str(value or 0)).quantize(Decimal('0.01'))

def paid(row):
    return sum((amount(p['amount']) for p in row.get('payments', [])), Decimal(0))

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--db', type=Path, default=Path('runtime/warehouse.sqlite3'))
    p.add_argument('--base', default='http://127.0.0.1:8765')
    p.add_argument('--output', type=Path)
    a = p.parse_args()
    require(a.base.startswith(('http://127.0.0.1:', 'http://localhost:')), 'Use a local service.')
    if a.source.suffix.lower() == '.zip':
        with ZipFile(a.source) as z:
            files = [f for f in z.infolist() if f.filename.lower().endswith('.json')]
            require(len(files) == 1 and files[0].file_size <= 128*1024*1024, 'Expected one bounded JSON member.')
            raw = z.read(files[0])
    else:
        require(a.source.stat().st_size <= 128*1024*1024, 'Source exceeds size limit.')
        raw = a.source.read_bytes()
    fingerprint = hashlib.sha256(raw).hexdigest()
    require(fingerprint == FINGERPRINT, 'This verifier targets the supplied December 10 snapshot only.')
    s = json.loads(raw, parse_float=Decimal)['stores']
    customers = [r for r in s['invoices'] if r['status'] == 'new' and r['accountPartyType'] == 'customer']
    partners = [r for r in s['invoices'] if r['status'] == 'new' and r['accountPartyType'] in {'supplier', 'importer'}]
    purchases = [r for r in s['supplierPurchases'] if r.get('status') != 'cancelled']
    expected = {'revenue':sum(amount(r['subtotal'])-amount(r['discount']) for r in customers),
                'orders':len(customers), 'payments':sum(paid(r) for r in customers),
                'receivables':sum(max(Decimal(0),amount(r['total'])-paid(r)) for r in customers),
                'customer_discounts':sum(amount(r['discount']) for r in customers),
                'vendor_spend':sum(amount(r['total']) for r in purchases),
                'vendor_payments':sum(paid(r) for r in purchases),
                'operating_expenses':sum(amount(r['amount']) for r in s['expenses'])}
    def get(path, query=None):
        url = a.base.rstrip('/') + '/api/' + path + ('?' + urlencode(query) if query else '')
        with urlopen(url, timeout=60) as response:
            require(response.status == 200, 'Unexpected HTTP status: '+path)
            return json.load(response)
    require(get('ready') == {'ready':True,'demo_mode':False}, 'Wrong source mode or warehouse not ready.')
    reports = {page:get('view/'+page) for page in PAGES}
    for page, report in reports.items():
        require(report['source_loaded'] and not report['demo_mode'], 'Wrong report mode: '+page)
    kpis = {k['key']:k['value'] for r in reports.values() for k in r['kpis']}
    home = get('v1/view/home')
    briefing_sales = next(story['value'] for story in home['stories'] if story['kind'] == 'sales')
    require(amount(briefing_sales) == amount(expected['revenue']), 'Briefing merchandise revenue mismatch.')
    briefing = home['operating_brief']
    require(briefing == reports['executive']['operating_brief'], 'Executive and home document scopes differ.')
    expected_accounts = {
        'sales': (len(customers), expected['revenue']),
        'purchases': (len(purchases), expected['vendor_spend']),
        'account_documents': (len(partners), sum(amount(row['subtotal']) - amount(row['discount']) for row in partners)),
    }
    for group, (documents, value) in expected_accounts.items():
        require(briefing[group]['documents'] == documents and amount(briefing[group]['amount']) == amount(value),
                'Operating document group mismatch: ' + group)
    require(amount(briefing['sales']['paid']) == expected['payments'], 'Operating payment mismatch.')
    require(amount(briefing['sales']['open']) == expected['receivables'], 'Operating balance mismatch.')
    departments = get('v1/view/store')['departments']
    for category in departments:
        scoped = get('view/executive', {'category': category['id']})['operating_brief']['sales']
        comparable = scoped['amount'] is not None and category['sales'] is not None
        require((scoped['amount'] is None and category['sales'] is None) or
                (comparable and amount(scoped['amount']) == amount(category['sales'])), 'Scoped category mismatch: ' + category['id'])
        require(scoped['paid'] is None and scoped['open'] is None, 'Whole-document amounts leaked into category scope.')
    finance_tables = {table['key']: table for table in reports['finance']['tables']}
    require({row['party_type'] for row in finance_tables['invoices']['rows']} == {'customer'}, 'Customer invoice table contains partner accounts.')
    require({row['party_type'] for row in finance_tables['partner_invoices']['rows']} == {'supplier', 'importer'},
            'Partner document table contains customer accounts.')
    registry = get('v1/metrics')['metrics']
    require(amount(registry['revenue']['value']) == amount(expected['revenue']), 'Semantic default revenue mismatch.')
    require(amount(registry['receivables']['value']) == amount(expected['receivables']), 'Semantic receivables mismatch.')
    require(not registry['net_profit']['available'], 'The original source does not support net profit.')
    for key, value in expected.items():
        require(amount(kpis[key]) == amount(value), 'Source/API discrepancy: '+key)
    for key in ('margin','costed_cogs','costed_profit'):
        require(kpis[key] is None, 'Unsupported profitability: '+key)
    require(kpis['cost_coverage'] == 0, 'Unexpected cost coverage.')
    for page in ('executive','finance'):
        metrics = {x['key']:x['value'] for x in reports[page]['kpis']}
        for key in ('revenue','receivables'):
            require(amount(metrics[key]) == amount(expected[key]), 'Cross-page mismatch: '+page+'/'+key)
    with sqlite3.connect(a.db.resolve().as_uri()+'?mode=ro', uri=True) as conn:
        require(conn.execute('PRAGMA integrity_check').fetchone()[0]=='ok','SQLite integrity failed.')
        state = {k:json.loads(v) for k,v in conn.execute('SELECT state_key,value FROM warehouse_state')}
        require(state['active']['source_fingerprint']==fingerprint,'Warehouse fingerprint mismatch.')
        summary=state['summary']
        require(summary['total_records']==sum(map(len,s.values())),'Source inventory discrepancy.')
        for table, rec in summary['reconciliation'].items():
            require(conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]==rec['loaded'], 'Warehouse count mismatch: '+table)
        require(len(summary['source_inventory'])==len(s),'Source store count mismatch.')
    for intent in INTENTS:
        for language in ('en','ar'):
            r=get('copilot',{'intent':intent,'language':language})
            require(r['source_loaded'] and not r['demo_mode'] and r['snapshot']==fingerprint,'Copilot source mismatch.')
    # Reconcile all three known branch slices against the raw invoice headers.
    for branch in s['branches']:
        scoped=[r for r in customers if r.get('branchId')==branch['id']]
        r=get('view/executive',{'branch':branch['id']})
        metrics={x['key']:x['value'] for x in r['kpis']}
        require(amount(metrics['revenue'])==amount(sum(amount(x['subtotal'])-amount(x['discount']) for x in scoped)), 'Branch revenue mismatch.')
    with urlopen(a.base.rstrip('/')+'/api/export/executive/invoices.csv',timeout=60) as response:
        require(response.headers.get('X-ABO-Data-Mode')=='authorized','CSV data mode mismatch.')
        rows=list(csv.DictReader(io.StringIO(response.read().decode('utf-8-sig'))))
        require(len(rows)==len(customers),'CSV invoice count mismatch.')
        require(not {'customerPhone','password','passwordHash','data_mode'}.intersection(rows[0]),'Restricted or unexpected export column.')
    result={'status':'passed','source_fingerprint':fingerprint,'source_stores':len(s),'source_records':sum(map(len,s.values())),
            'curated_records':summary['curated_records'],'quarantined_records':summary['quarantined_records'],
            'quality_findings':summary['issue_count'],'quality_severity':summary['by_severity'],
            'independently_reconciled_kpis':{k:str(v) for k,v in expected.items()},
            'report_api_checks':len(PAGES),'copilot_checks':len(INTENTS)*2,'branch_checks':len(s['branches']),
            'verified_new_surface': ['home revenue', 'metric registry revenue', 'metric registry receivables', 'net profit unavailable'],
            'document_groups': {key: {'documents': count, 'amount': str(value)} for key, (count, value) in expected_accounts.items()},
            'category_scope_checks': len(departments), 'finance_party_separation': 'passed',
            'warehouse_table_count_checks':len(summary['reconciliation']),'sqlite_integrity':'ok','csv_invoice_rows':len(rows)}
    out=json.dumps(result,indent=2)
    print(out)
    if a.output:
        a.output.write_text(out+'\n',encoding='utf-8')

if __name__=='__main__':
    main()
