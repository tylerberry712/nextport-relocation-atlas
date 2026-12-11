"""Shared, original observatory identity. SVG graphics encode actual weights."""
from pathlib import Path
import html
import math

CSS=(Path(__file__).resolve().parent/'assets/style.css').read_text()

def orbit(weights):
    total=sum(weights.values()) or 1
    keys=list(weights)
    colors=['#E45D35','#2748DE','#14796F','#AB417F','#9B7525']
    labels=['RENT','MOMENTUM','FINANCE','WEATHER','RECREATION']
    rings=[];legend=[]
    for i,k in enumerate(keys):
        r=45+i*15;c=2*math.pi*r;pct=100*weights[k]/total
        rings.append(f'<circle cx="126" cy="126" r="{r}" fill="none" stroke="#DEDCCD" stroke-width="7"/><circle cx="126" cy="126" r="{r}" fill="none" stroke="{colors[i]}" stroke-width="7" stroke-linecap="round" stroke-dasharray="{c*pct/100:.4f} {c:.4f}" transform="rotate(-90 126 126)"/>')
        legend.append(f'<span><i style="background:{colors[i]}"></i>{labels[i]} <b>{pct:.1f}%</b></span>')
    return '<div class="orbit-card"><div class="eyebrow">Priority orbit / live mix</div><svg viewBox="0 0 252 252" role="img" aria-label="Five concentric rings showing normalized priority weights">'+''.join(rings)+'<text x="126" y="123" text-anchor="middle" fill="#2439AC" font-size="27" font-family="monospace">100%</text><text x="126" y="142" text-anchor="middle" fill="#5D6178" font-size="8" font-family="monospace" letter-spacing="2">YOUR MIX</text></svg><div class="orbit-legend">'+''.join(legend)+'</div></div>'

def hero_markup(kicker,title,text,weights):
    return f'<section class="hero"><div class="topo" aria-hidden="true"></div><div class="hero-copy"><div class="eyebrow"><span class="live-dot"></span>{html.escape(kicker)}</div><h1>{title}</h1><p>{html.escape(text)}</p><div class="hero-spec"><span>3,222 COUNTY RECORDS</span><span>05 PRIORITIES</span><span>ONE NEXT CHAPTER ↗</span></div></div>{orbit(weights)}</section>'

def ticket_markup(row,strengths,population):
    rent=f'${row.rent:,.0f}/mo' if row.rent==row.rent else 'Rent unavailable'
    coords=f'{row.INTPTLAT:.2f}° / {row.INTPTLONG:.2f}°'
    return f'<article class="ticket"><div class="ticket-main"><div class="eyebrow">DESTINATION 01 <span class="pill">LEADING MATCH</span></div><h2>{html.escape(row.label)}</h2><p>Largest contributions: {html.escape(strengths)}.</p><div class="ticket-meta"><span>{rent}</span><span>{population}</span></div><div class="coordinates">FIPS {row.GEOID} / {coords}</div></div><div class="ticket-stub"><span class="eyebrow">FIT INDEX</span><strong>{row.fit:.1f}</strong><span>OUT OF 100</span><div class="barcode" aria-hidden="true"></div><small>YOUR PRIORITIES. YOUR ROUTE.</small></div></article>'

def mini_markup(row):
    rent=f'${row.rent:,.0f}/mo' if row.rent==row.rent else 'Rent unavailable'
    return f'<article class="mini"><div class="eyebrow">ROUTE {int(row.selected_rank):02} <span class="mini-score">{row.fit:.1f}</span></div><b>{html.escape(row.label)}</b><div class="mini-bottom"><span>{rent}</span><span>FIPS {row.GEOID}</span></div></article>'
