from pathlib import Path
import pandas as pd
import numpy as np
import argparse

parser=argparse.ArgumentParser()
parser.add_argument('--root',type=Path,default=Path('.'))
a=parser.parse_args(); root=a.root
rng=np.random.default_rng(42)

def locate(folder,name):
    matches=list((root/'data/raw'/folder).rglob(name))
    if len(matches)!=1: raise ValueError(f'Expected one {name}, found {matches}')
    return matches[0]

def generate(workspace,sales):
    out=root/'data/synthetic'/workspace; out.mkdir(parents=True,exist_ok=True)
    suppliers=pd.DataFrame({'supplier_id':[f'S{i:03}' for i in range(1,21)],'lead_time_days':rng.integers(2,15,20)})
    products=pd.DataFrame({'product_id':sorted(sales.product_id.unique())})
    products['supplier_id']=rng.choice(suppliers.supplier_id,len(products))
    products['unit_cost']=rng.integers(10,100,len(products)) if workspace=='pharma' else (products.product_id.map(sales.groupby('product_id').unit_price.median())*0.65).round(2)
    if workspace=='pharma': products['unit_price']=(products.unit_cost*1.35).round(2)
    products['currency']='SIMULATED_INR' if workspace=='pharma' else 'BRL'
    lookup=products.set_index('product_id'); rows=[]; purchases=[]; costs=[]
    for pid,g in sales.groupby('product_id'):
        p=lookup.loc[pid]; stock=0.0
        for row in g.sort_values('date').itertuples():
            sold=float(row.quantity); opening=stock
            waste=round(opening*0.01,3) if workspace=='pharma' else 0.0
            receipt=max(0.0, sold+waste+max(1,sold*0.2)-opening)
            stock=opening+receipt-sold-waste
            key=f'{pid}_{row.date:%Y%m%d}'
            rows.append((key,pid,row.date,opening,receipt,sold,waste,stock))
            if receipt>0: purchases.append((key,pid,p.supplier_id,row.date,receipt,p.unit_cost,receipt*p.unit_cost))
            costs.append((key,pid,row.date,sold*p.unit_cost,waste*p.unit_cost,round(sold*p.unit_cost*0.08,2)))
    inventory=pd.DataFrame(rows,columns=['movement_id','product_id','date','opening_stock','receipts','observed_sales','simulated_expiry_waste','closing_stock'])
    assert np.allclose(inventory.opening_stock+inventory.receipts-inventory.observed_sales-inventory.simulated_expiry_waste,inventory.closing_stock)
    assert (inventory.closing_stock>=-1e-8).all()
    tables={'suppliers':suppliers,'product_costs':products,'inventory':inventory,'purchase_receipts':pd.DataFrame(purchases,columns=['receipt_id','product_id','supplier_id','receipt_date','quantity','unit_cost','total_cost']),'operating_costs':pd.DataFrame(costs,columns=['movement_id','product_id','date','cost_of_goods','expiry_loss','operating_expense'])}
    for name,df in tables.items():
        df['is_synthetic']=True; df['workspace']=workspace; df.to_csv(out/f'{name}.csv',index=False)
    print(workspace,{k:len(v) for k,v in tables.items()})

orders=pd.read_csv(locate('olist','olist_orders_dataset.csv'))
items=pd.read_csv(locate('olist','olist_order_items_dataset.csv'))
x=items.merge(orders[['order_id','order_status','order_purchase_timestamp']],on='order_id',validate='many_to_one')
x=x[x.order_status.eq('delivered')].copy(); x['date']=pd.to_datetime(x.order_purchase_timestamp).dt.normalize(); x=x.dropna(subset=['date','product_id','price'])
x=x.groupby(['product_id','date']).agg(quantity=('order_id','size'),unit_price=('price','mean')).reset_index()
generate('olist',x)
p=pd.read_csv(locate('pharma','salesdaily.csv')); date=p.columns[0]; p[date]=pd.to_datetime(p[date]); categories=['M01AB','M01AE','N02BA','N02BE','N05B','N05C','R03','R06']
p=p.melt(id_vars=date,value_vars=categories,var_name='product_id',value_name='quantity').rename(columns={date:'date'}); p['quantity']=pd.to_numeric(p.quantity,errors='raise'); assert p.quantity.notna().all() and (p.quantity>=0).all(); p=p.groupby(['product_id','date'],as_index=False).quantity.sum(); generate('pharma',p)
