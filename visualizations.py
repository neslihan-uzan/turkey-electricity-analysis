"""Raporun 12 numaralı grafiği ve kapak göstergeleri (Matplotlib)."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
INK = '#172B3A'
TEAL = '#008E83'
LIME = '#63A66C'
GOLD = '#EDB541'
BLUE = '#438EC0'
RUST = '#C96648'
PURPLE = '#7963AD'
CHAR = '#53616D'
GRAY = '#B5C4C9'
BG = '#F5F9F8'
names = {'Coal': 'Kömür', 'Gas': 'Doğal gaz', 'Hydro': 'Hidroelektrik', 'Wind': 'Rüzgâr', 'Solar': 'Güneş', 'Other': 'Diğer'}
palette = {'Coal': CHAR, 'Gas': RUST, 'Hydro': BLUE, 'Wind': TEAL, 'Solar': GOLD, 'Other': PURPLE}
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10.5, 'text.color': INK, 'axes.labelcolor': INK, 'xtick.color': INK, 'ytick.color': INK, 'axes.edgecolor': '#C2D0D0', 'axes.spines.top': False, 'axes.spines.right': False, 'axes.spines.left': False, 'axes.titleweight': 'bold', 'axes.titlecolor': INK, 'figure.facecolor': 'white', 'axes.facecolor': 'white', 'savefig.dpi': 240})

def fmt(n, d=1):
    return f'{n:,.{d}f}'.replace(',', '!').replace('.', ',').replace('!', '.')

def trfmt(n, pos):
    return fmt(n, 0)

def numax(a, axis='y'):
    getattr(a, f'{axis}axis').set_major_formatter(FuncFormatter(trfmt))

def axstyle(a, axis='y'):
    a.set_axisbelow(True)
    a.grid(axis=axis, color='#DCE7E7', lw=0.7)
    a.tick_params(length=0, pad=5)
    numax(a, axis)

def create_figures(tables, out):
    """Hesaplanmış tabloları çiz; tüm grafikler yalnızca verilerden oluşturulur."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    g = tables['generation']
    annual = tables['annual']
    w = annual.World_TWh
    pop = annual.Population
    pc = annual.kWh_per_person
    metrics = tables['summary_metrics']['value']
    cap = tables['capacity']
    em = tables['emissions']
    mt = tables['monthly_comparison']
    monthly = tables['monthly_demand']
    t = tables['teias_comparison'].rename(columns={'difference': 'gap'})
    vol = tables['sector_consumption'].filter(like='_approx_TWh')
    vol.columns = vol.columns.str.replace('_approx_TWh', '', regex=False)
    shares = vol

    def save(fig, name, pad=0.12):
        fig.savefig(out / (name + '.png'), bbox_inches='tight', pad_inches=pad)
        plt.close(fig)

    # Kapak — üç temel gösterge
    fig, axs = plt.subplots(1, 3, figsize=(7.5, 1.76))
    for a, value, desc, clr in zip(axs, ['%' + fmt(metrics['turkey_demand_growth_pct']), '%' + fmt(metrics['wind_solar_share_2025_pct']), '%' + fmt(metrics['jan_oct_2026_hydro_growth_pct'])], ['2015–2025\nElektrik Talebi Artışı', '2025\nRüzgâr ve Güneşin\nÜretimdeki Payı', '2026 Ocak–Ekim\nHidroelektrik\nÜretim Artışı'], [TEAL, GOLD, BLUE]):
        a.set_xlim(0, 1)
        a.set_ylim(0, 1)
        a.axis('off')
        a.add_patch(plt.Rectangle((0, 0.89), 0.92, 0.055, color=clr))
        a.text(0, 0.65, value, fontsize=27, weight='bold', color=INK, va='center')
        a.text(0, 0.46, desc, fontsize=9.8, va='top', linespacing=1.17)
    fig.subplots_adjust(wspace=0.17, left=0.01, right=0.99, bottom=0.02, top=0.98)
    save(fig, 'summary', 0.08)

    # Şekil 1 — gerçek talep değerleri
    fig, axs = plt.subplots(1, 2, figsize=(7.5, 2.15), gridspec_kw={'wspace': 0.35})
    for a, ser, title, c in [(axs[0], g.Demand, 'Türkiye (TWh)', TEAL), (axs[1], w, 'Dünya (TWh)', PURPLE)]:
        a.plot(ser.index, ser, color=c, linewidth=2.9)
        a.fill_between(ser.index, ser, 0, color=c, alpha=0.09)
        a.set_title(title, loc='left', fontsize=12)
        a.set_ylim(0, ser.max() * 1.19)
        a.set_xticks([2015, 2020, 2025])
        axstyle(a)
        a.scatter([2015, 2025], [ser.iloc[0], ser.iloc[-1]], s=24, c=c, zorder=3)
        a.annotate(fmt(ser.iloc[0], 1), (2015, ser.iloc[0]), xytext=(4, 12), textcoords='offset points', color=c, weight='bold', fontsize=9, bbox=dict(facecolor='white', edgecolor='none', pad=1))
        a.annotate(fmt(ser.iloc[-1], 1), (2025, ser.iloc[-1]), xytext=(-4, 7), ha='right', textcoords='offset points', color=c, weight='bold', fontsize=9)
    save(fig, 'demand_absolute')

    # Şekil 2 — 2015 bazlı endeks
    fig, a = plt.subplots(figsize=(7.5, 2.0))
    a.plot(g.index, g.Demand / g.Demand.iloc[0] * 100, color=TEAL, lw=2.8, label='Türkiye')
    a.plot(w.index, w / w.iloc[0] * 100, color=PURPLE, lw=2.5, label='Dünya')
    a.set_xticks([2015, 2017, 2019, 2021, 2023, 2025])
    a.set_ylim(98, 139)
    a.set_xlim(2015, 2025.55)
    axstyle(a)
    a.legend(loc='upper left', frameon=False, ncol=2)
    a.set_ylabel('2015 = 100')
    save(fig, 'demand')

    # Şekil 3 — nüfus ve kişi başına talep
    fig, a = plt.subplots(figsize=(7.5, 1.61))
    a.set_xlim(0, 1)
    a.set_ylim(0, 1)
    a.axis('off')
    cols = [0.0, 0.49, 0.7, 0.88]
    for x, label in zip(cols, ['Gösterge', '2015', '2025', 'Değişim']):
        a.text(x, 0.88, label, fontsize=9.5, fontweight='bold', va='center', ha='left', color=CHAR)
    rows = [('Nüfus', fmt(pop.iloc[0] / 1000000.0) + ' milyon', fmt(pop.iloc[-1] / 1000000.0) + ' milyon', (pop.iloc[-1] / pop.iloc[0] - 1) * 100), ('Kişi Başına Elektrik Talebi', fmt(pc.iloc[0], 0) + ' kWh', fmt(pc.iloc[-1], 0) + ' kWh', (pc.iloc[-1] / pc.iloc[0] - 1) * 100), ('Toplam Elektrik Talebi', fmt(g.Demand.iloc[0]) + ' TWh', fmt(g.Demand.iloc[-1]) + ' TWh', (g.Demand.iloc[-1] / g.Demand.iloc[0] - 1) * 100)]
    for yy, (name, start, end, change), c in zip([0.67, 0.4, 0.13], rows, [CHAR, BLUE, TEAL]):
        a.axhline(yy + 0.11, color='#DCE7E7', lw=0.7)
        for x, label_text in zip(cols, [name, start, end, '+%' + fmt(change)]):
            a.text(x, yy, label_text, fontsize=9.5, va='center', ha='left', fontweight='bold' if x == cols[-1] else 'normal', color=c if x == cols[-1] else INK)
    fig.subplots_adjust(left=0.015, right=0.99, bottom=0.04, top=0.98)
    save(fig, 'population_comparison', 0.08)

    # Şekil 4 — yaklaşık sektör tüketimi
    fig, a = plt.subplots(figsize=(7.5, 2.85))
    labels = list(shares.columns)
    idx = np.arange(len(labels))
    a.barh(idx + 0.16, vol.loc[2022], height=0.3, color=GRAY, label='2022')
    a.barh(idx - 0.16, vol.loc[2024], height=0.3, color=TEAL, label='2024')
    a.set_yticks(idx, labels)
    a.invert_yaxis()
    a.set_xlim(0, 154)
    a.set_xlabel('TWh (yaklaşık)')
    axstyle(a, 'x')
    a.legend(loc='lower right', frameon=False, ncol=2)
    for i in range(len(labels)):
        for yy, yr, c in [(i + 0.16, 2022, CHAR), (i - 0.16, 2024, TEAL)]:
            a.text(vol.loc[yr, labels[i]] + 2, yy, fmt(vol.loc[yr, labels[i]]), va='center', fontsize=9, color=c)
    save(fig, 'sector_consumption')
    sources = ['Coal', 'Gas', 'Hydro', 'Wind', 'Solar', 'Other']
    mix = g[sources[:-1]].copy()
    mix['Other'] = g['Total generation'] - mix.sum(axis=1)

    # Şekil 5 — toplam üretim karması
    fig, a = plt.subplots(figsize=(7.5, 2.65))
    base = np.zeros(len(mix))
    for c in sources:
        a.bar(mix.index, mix[c], bottom=base, color=palette[c], width=0.75, label=names[c])
        base += mix[c].values
    a.set_ylabel('TWh')
    a.set_xticks([2015, 2017, 2019, 2021, 2023, 2025])
    a.set_ylim(0, 390)
    axstyle(a)
    a.legend(ncol=3, loc='upper center', bbox_to_anchor=(0.5, -0.18), frameon=False, fontsize=9)
    save(fig, 'generation')

    # Şekil 6 — kaynak bazlı üretim değişimi
    fig, a = plt.subplots(figsize=(7.5, 2.15))
    delta = mix.loc[2025] - mix.loc[2015]
    ix = np.arange(len(sources))
    a.barh(ix, delta, color=[palette[c] for c in sources], height=0.62)
    a.set_yticks(ix, [names[c] for c in sources])
    a.invert_yaxis()
    a.axvline(0, color=INK, lw=0.9)
    a.set_xlim(-29, 55)
    a.set_xlabel('2015–2025 üretim değişimi (TWh)')
    axstyle(a, 'x')
    for i, c in enumerate(sources):
        x = delta[c]
        a.text(x + (1 if x >= 0 else -1), i, ('+' if x >= 0 else '−') + fmt(abs(x)), va='center', ha='left' if x >= 0 else 'right', weight='bold', fontsize=9)
    save(fig, 'generation_changes')

    # Şekil 7 — kurulu güç karşılaştırması
    fig, a = plt.subplots(figsize=(7.5, 2.28))
    sel = ['Solar', 'Wind', 'Hydro', 'Gas', 'Coal']
    ix = np.arange(len(sel))
    for offset, yr, clr in [(-0.24, 2015, GRAY), (0, 2020, '#91A8B9'), (0.24, 2025, None)]:
        vals = cap.loc[yr, sel]
        a.bar(ix + offset, vals, width=0.225, color=clr or [palette[c] for c in sel])
        for j, c in enumerate(sel):
            z = vals[c]
            a.text(j + offset, z + 0.65 + (1.5 if c == 'Gas' and yr == 2025 else 0), fmt(z, 2 if c == 'Solar' and yr == 2015 else 1), ha='center', fontsize=7.5, color=INK if yr == 2025 else CHAR, weight='bold' if yr == 2025 else 'normal')
    a.set_xticks(ix, [names[c] for c in sel])
    a.set_ylabel('GW')
    a.set_ylim(0, 38)
    a.set_axisbelow(True)
    a.grid(axis='y', color='#DCE7E7', lw=0.7)
    a.tick_params(length=0, pad=5)
    a.yaxis.set_major_formatter(FuncFormatter(lambda x, p: fmt(x, 0)))
    a.text(0.01, 1.03, '2015: Açık gri     2020: Mavi-gri     2025: Kaynak renkleri', transform=a.transAxes, fontsize=9.2, weight='bold')
    save(fig, 'capacity', 0.08)

    # Şekil 8 — emisyon ve emisyon yoğunluğu
    fig, axs = plt.subplots(1, 2, figsize=(7.5, 2.1), gridspec_kw={'wspace': 0.38})
    for a, col, title, c in [(axs[0], 'Emissions (MtCO2e)', 'Toplam emisyon (MtCO₂e)', RUST), (axs[1], 'Emissions intensity (gCO2e/kWh)', 'Yoğunluk (gCO₂e/kWh)', TEAL)]:
        z = em[col]
        a.plot(z.index, z, color=c, lw=2.7)
        a.set_xticks([2015, 2020, 2025])
        a.set_title(title, loc='left', fontsize=10.5)
        axstyle(a)
        a.set_ylim(min(z) * 0.88, max(z) * 1.12)
        a.annotate(fmt(z.iloc[0]), (2015, z.iloc[0]), xytext=(5, 13), textcoords='offset points', fontsize=9, color=c, weight='bold', bbox=dict(facecolor='white', edgecolor='none', pad=1))
        a.annotate(fmt(z.iloc[-1]), (2025, z.iloc[-1]), xytext=(-3, 9), ha='right', textcoords='offset points', fontsize=9, color=c, weight='bold', bbox=dict(facecolor='white', edgecolor='none', pad=1))
    save(fig, 'emissions')

    # Şekil 9 — aylık talep
    fig, a = plt.subplots(figsize=(7.5, 2.0))
    ml = ['Oca', 'Şub', 'Mar', 'Nis', 'May', 'Haz', 'Tem', 'Ağu', 'Eyl', 'Eki']
    a.plot(ml, monthly[2025], lw=2.3, color=GRAY, marker='o', ms=4, label='2025')
    a.plot(ml, monthly[2026], lw=2.7, color=TEAL, marker='o', ms=4, label='2026')
    a.set_ylabel('TWh')
    a.set_ylim(23, 39)
    axstyle(a)
    a.legend(ncol=2, loc='upper left', frameon=False)
    save(fig, 'monthly_demand')

    # Şekil 10 — Ocak–Ekim üretim karması
    fig, a = plt.subplots(figsize=(7.5, 2.6))
    sel = ['Coal', 'Gas', 'Hydro', 'Wind', 'Solar']
    x = np.arange(5)
    a.bar(x - 0.18, mt.loc[sel, 2025], width=0.36, color=GRAY, label='2025 Oca–Eki')
    a.bar(x + 0.18, mt.loc[sel, 2026], width=0.36, color=[palette[c] for c in sel], label='2026 Oca–Eki')
    a.set_xticks(x, [names[c] for c in sel])
    a.set_ylabel('TWh')
    a.set_ylim(0, 114)
    axstyle(a)
    a.text(0.01, 1.03, 'Gri: 2025 Ocak–Ekim    Renkli: 2026 Ocak–Ekim', transform=a.transAxes, ha='left', fontsize=10, weight='bold')
    for i, c in enumerate(sel):
        for sh, yr, clr in [(-0.18, 2025, CHAR), (0.18, 2026, INK)]:
            a.text(i + sh, mt.loc[c, yr] + 2, fmt(mt.loc[c, yr]), ha='center', fontsize=8.4, color=clr, weight='bold' if yr == 2026 else 'normal')
    save(fig, 'monthly_sources')

    # Şekil 11 — hidroelektrik ve gaz
    fig, a = plt.subplots(figsize=(7.5, 2.25))
    a.plot(g.index, g.Hydro, color=BLUE, lw=2.8, marker='o', ms=3.8, label='Hidroelektrik')
    a.plot(g.index, g.Gas, color=RUST, lw=2.8, marker='o', ms=3.8, label='Doğal gaz')
    a.set_xticks([2015, 2017, 2019, 2021, 2023, 2025])
    a.set_ylabel('TWh')
    a.set_ylim(35, 123)
    axstyle(a)
    a.legend(ncol=2, frameon=False, loc='lower center', bbox_to_anchor=(0.5, 1.025))
    a.annotate('2019: ' + fmt(g.loc[2019, 'Hydro']), (2019, g.loc[2019, 'Hydro']), xytext=(-35, 12), textcoords='offset points', fontsize=9, color=BLUE, weight='bold')
    a.annotate('2021: ' + fmt(g.loc[2021, 'Gas']), (2021, g.loc[2021, 'Gas']), xytext=(-30, 13), textcoords='offset points', fontsize=9, color=RUST, weight='bold')
    save(fig, 'hydro_gas')

    # Şekil 12 — TEİAŞ–Ember farkı
    fig, a = plt.subplots(figsize=(7.5, 2.25))
    b = a.bar(t.index, t.gap, color=[GRAY] * 6 + [RUST], width=0.65)
    a.set_xticks(t.index)
    a.set_ylabel('TWh')
    a.set_ylim(0, 16)
    axstyle(a)
    for i, r in t.iterrows():
        a.text(i, r.gap + 0.45, fmt(r.gap), ha='center', weight='bold', fontsize=10)
    save(fig, 'teias_gap')
