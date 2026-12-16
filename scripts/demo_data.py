"""Independent deterministic fictional records; never use as real company evidence."""
import json
from datetime import date, timedelta
from pathlib import Path


def generate(path: Path):
    branches = [{'id': f'b{i}', 'name': f'Demo Branch {i}'} for i in range(1, 4)]
    customers = [{'id': f'c{i}', 'name': f'Demo Customer {i:02}'} for i in range(1, 25)]
    products = [{'id': f'p{i}', 'name': f'Demo SKU {i:02}', 'costPrice': 30+i*7} for i in range(1, 13)]
    suppliers = [{'id': f'v{i}', 'name': f'Demo Supplier {i}', 'type': 'supplier'} for i in range(1, 5)]
    invoices, purchases = [], []
    for i in range(1, 121):
        dt = str(date(2026, 9, 1)+timedelta(days=(i-1)//2))
        sku = 1+i%12; qty = 1+i%5; price = 70+sku*11+i%9; gross = qty*price
        discount = gross//10 if i%4 == 0 else 0
        invoices.append({'id':f'i{i}', 'number':f'DEMO-{i:04}', 'invoiceDate':dt,'status':'new',
            'customerId':f'c{1+i%24}', 'branchId':f'b{1+i%3}', 'accountPartyType':'customer',
            'subtotal':gross,'discount':discount,'total':gross-discount,
            'items':[{'productId':f'p{sku}','name':f'Demo SKU {sku:02}','qty':qty,'unitPrice':price,'unitCost':30+sku*7,'lineTotal':gross}],
            'payments':[{'id':f'pay{i}','amount':(gross-discount) if i%5 else (gross-discount)//2,'method':'Cash','date':dt}]})
    for i in range(1, 17):
        sku=1+i%12; cost=30+sku*7; qty=10+i
        purchases.append({'id':f'purchase{i}', 'supplierId':f'v{1+i%4}', 'branchId':f'b{1+i%3}',
            'date':str(date(2026,9,1)+timedelta(days=i*2)), 'total':cost*qty,
            'items':[{'productId':f'p{sku}','qty':qty,'unitCost':cost,'lineTotal':cost*qty}],
            'payments':[{'id':f'pp{i}','amount':cost*qty//2}]})
    balances = [{'id':f'stock{i}', 'productId':f'p{i}', 'branchId':f'b{1+i%3}', 'locationId':f'loc{1+i%3}', 'date':'2026-10-30', 'qty':0 if i%5==0 else 3*i, 'unitCost':30+i*7} for i in range(1,13)]
    movements = [{'id':f'move{i}', 'productId':f'p{i}', 'branchId':f'b{1+i%3}', 'locationId':f'loc{1+i%3}', 'date':'2026-10-29','qty':-i,'movementType':'sale'} for i in range(1,13)]
    expenses = [{'id':f'exp{i}', 'date':f'2026-09-{i:02}', 'branchId':f'b{1+i%3}', 'amount':150+i*10,'expenseType':'demo operations'} for i in range(1,8)]
    returns = [{'id':'return1','invoiceId':'i1','date':'2026-09-03','returnedValue':92,'replacementValue':0,'amount':0,'returnType':'refund','returnedItems':[{'productId':'p2','qty':1,'unitPrice':92}]}]
    data={'metadata' :{'abo_demo':True}, 'stores':{'branches':branches,'customers':customers,'products':products,'suppliers':suppliers,'invoices':invoices,'supplierPurchases':purchases,'inventoryBalances':balances,'inventoryMovements':movements,'expenses':expenses,'returns':returns}}
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data,indent=2),encoding='utf-8')
    return path
