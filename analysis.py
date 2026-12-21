from pathlib import Path
import sys
import pandas as pd
import matplotlib.pyplot as plt
import openpyxl

def run(raw, out):
    out.mkdir(parents=True, exist_ok=True)
    y=pd.read_csv(raw/'release_generation_yearly_global.csv')
    m=pd.read_csv(raw/'release_generation_monthly_global.csv',parse_dates=['Date'])
    v='Generation (TWh)'; s='Electricity source'
    a=y[y['ISO 3 code'].eq('TUR') & y.Year.between(2015,2025)].pivot(index='Year',columns=s,values=v)
    w=y[y.Area.eq('World') & y.Year.between(2015,2025) & y[s].eq('Demand')].set_index('Year')[v]
    pop=pd.read_excel(next(raw.glob('Cins*.xlsx')),header=1).dropna(subset=['Yıl','Toplam']); pop=pop[pd.to_numeric(pop['Yıl'],errors='coerce').notna()].copy();pop['Yıl']=pop['Yıl'].astype(int)
    annual=pd.DataFrame({'Turkey_TWh':a.Demand,'World_TWh':w,'Population':pop.set_index('Yıl')['Toplam']}).loc[2015:2025]; annual['kWh_per_person']=annual.Turkey_TWh*1e9/annual.Population; annual['Turkey_index']=annual.Turkey_TWh/annual.Turkey_TWh.iloc[0]*100;annual['World_index']=annual.World_TWh/annual.World_TWh.iloc[0]*100
    annual.to_csv(out/'annual.csv'); a.to_csv(out/'generation.csv')
    b=m[m['ISO 3 code'].eq('TUR') & m.Date.dt.year.isin([2025,2026]) & (m.Date.dt.month<=10)].copy(); b['Year']=b.Date.dt.year
    assert b.groupby(['Year',s]).Date.nunique().eq(10).all()
    monthly=b.groupby([s,'Year'])[v].sum().unstack();monthly['change_pct']=(monthly[2026]/monthly[2025]-1)*100;monthly.to_csv(out/'monthly_comparison.csv')
    rows=[]
    for f in sorted(raw.glob('20*.xlsx')):
        sheet=openpyxl.load_workbook(f,data_only=True)['Kaynaklara Göre']; vals={str(r[1]).strip():r[14] for r in sheet.values if isinstance(r[14],(int,float))}; year=int(f.name[:4]);rows.append([year,vals['GROSS DEMAND']/1000,vals['GROSS GENERATION']/1000])
    t=pd.DataFrame(rows,columns=['Year','TEIAS_demand','TEIAS_generation']).set_index('Year');t['Ember_demand']=a.Demand;t['difference']=t.TEIAS_demand-t.Ember_demand;t.to_csv(out/'teias_comparison.csv')
    fig,ax=plt.subplots(figsize=(8,4));annual[['Turkey_index','World_index']].plot(ax=ax);ax.set(title='Electricity demand growth | 2015 = 100',ylabel='Index',xlabel='');fig.tight_layout();fig.savefig(out/'demand.png',dpi=180);plt.close(fig)
    fig,ax=plt.subplots(figsize=(8,4));a[['Coal','Gas','Hydro','Wind','Solar']].plot(ax=ax);ax.set(title='Türkiye | Electricity generation by source',ylabel='TWh',xlabel='');fig.tight_layout();fig.savefig(out/'generation.png',dpi=180);plt.close(fig)
    print(annual.round(2));print(monthly.loc[['Demand','Coal','Gas','Hydro','Wind','Solar']]);print(t)
if __name__=='__main__': run(Path(sys.argv[1]),Path(sys.argv[2]) if len(sys.argv)>2 else Path('outputs'))
