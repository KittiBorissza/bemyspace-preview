"""Generate noindex public venue microsites from a reviewed public catalog snapshot.
Run from preview repository root. No credentials, writes only generated pages, profile CSS and a search-page patch.
"""
import json, re, html, unicodedata, pathlib, urllib.parse, urllib.request, os
P=pathlib.Path('.')
index=(P/'index.html').read_text()
# Fetch only the same intentionally published read-only endpoint the search uses.
# Local fixture is an explicit test-only option; CI fails closed on network errors.
if os.environ.get('BMS_LOCAL_FIXTURE'):
    snapshot=json.loads(pathlib.Path(os.environ['BMS_LOCAL_FIXTURE']).read_text())
else:
    endpoint=re.search(r"const CATALOG_URL='([^']+)'",index).group(1)
    key=re.search(r"const PUBLIC_KEY='([^']+)'",index).group(1)
    assert urllib.parse.urlparse(endpoint).scheme=='https' and urllib.parse.urlparse(endpoint).path=='/rest/v1/preview_catalog'
    snapshot=[]
    for offset in range(0,100000,250):
        u=endpoint+'?'+urllib.parse.urlencode(dict(select='id,payload',order='id.asc',limit=250,offset=offset))
        with urllib.request.urlopen(urllib.request.Request(u,headers={'apikey':key,'Accept':'application/json'}),timeout=30) as resp:
            batch=json.load(resp)
        assert isinstance(batch,list) and len(batch)<=250
        snapshot.extend(batch)
        if len(batch)<250: break
assert all(x['id']==x['payload']['id'] and x['payload'].get('public_listing') is True and not {'email','telefon'}.intersection(x['payload']) for x in snapshot)
rows=[x['payload'] for x in snapshot]
assert len(rows)==len({r['id'] for r in rows}) and len(rows)>=308, 'Expected at least 308 unique public listings'
sample={'BMS-0092':'helyszin-mindegy-jogakozpont.html','BMS-0167':'helyszin-lions-klub-pecs.html','BMS-0085':'helyszin-almafa-pszichologiai-centrum.html'}
def slug(s):
    return re.sub(r'[^a-z0-9]+','-',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()).strip('-')[:105]
def path(r): return sample.get(r['id'],f"helyszin-{slug(r['helyszin'])}-{r['id'].lower()}.html")
paths={r['id']:path(r) for r in rows}
assert len(set(paths.values()))==len(rows)
def esc(s): return html.escape(str(s),quote=True)
def urls(s):
    return list(dict.fromkeys(u.strip() for u in re.split(r'\s*\|\s*',str(s or '')) if urllib.parse.urlparse(u.strip()).scheme=='https' and urllib.parse.urlparse(u.strip()).netloc))
def link(u,t,cls=''):
    return f'<a class="{cls}" href="{esc(u)}" target="_blank" rel="noopener noreferrer">{esc(t)}</a>'
def text(r,k): return str(r.get(k) or '').strip()
def fmt_price(v):
    if re.fullmatch(r'\d+',v): return f'{int(v):,}'.replace(',',' ')+' Ft'
    return v
def price(r):
    low,high,day=(text(r,k) for k in ('oradij_min_ft','oradij_max_ft','napidij_ft'))
    if low: return (fmt_price(low) if not high or high==low else fmt_price(low).replace(' Ft','')+'–'+fmt_price(high))+' / óra'
    if high: return 'Legfeljebb '+fmt_price(high)+' / óra'
    if day: return fmt_price(day)+' / nap'
    return 'Ajánlatkérés' if 'ajánlatkérés' in text(r,'ar_statusz') else 'Ár egyeztetendő'
def value(r,k):
    v=text(r,k)
    return v.replace('igen','Igen') if v=='igen' else v
labels={
 'terulet_m2_lista':'Alapterület (m²)','belmagassag_m':'Belmagasság (m)','kapacitas_altalanos':'Befogadóképesség','kapacitas_joga':'Jógához','kapacitas_mozgas':'Mozgáshoz','kapacitas_kor':'Körben ülve','kapacitas_asztal':'Asztalokkal','kapacitas_ulo':'Ülőhely','kapacitas_szek_sor':'Széksorban','kapacitas_fekvo':'Fekvőhely','terem_szint':'Emelet / szint','terem_cim':'Terem címe',
 'matrac':'Jógamatrac','matrac_db':'Matracok száma','parna':'Párnák','takaro':'Takaró','jogablokk':'Jógatégla','heveder':'Jógaheveder','szek':'Szék','szek_db':'Székek száma','asztal':'Asztal','butor_mozgathato':'Mozgatható bútor','padlo':'Padló','padlofutes':'Padlófűtés','termeszetes_feny':'Természetes fény','tukor':'Tükör','tukor_eltakarhato':'Eltakarható tükör','klima':'Légkondicionáló','futes':'Fűtés','legtisztito':'Légtisztító','sotetitheto':'Sötétíthető','feny_szabalyozhato':'Szabályozható fény','csendes':'Csendes','hangszigetelt':'Hangszigetelés','zajkorlat':'Zajkorlátozás','hangtechnika':'Hangtechnika','mikrofon':'Mikrofon','wifi':'Wi-Fi','projektor':'Projektor','flipchart':'Flipchart','szinpad':'Színpad','balettrud':'Balettrúd','reformer':'Reformer','kezeloagy':'Kezelőágy','mosdo':'Mosdó','oltozo':'Öltöző','zuhany':'Zuhany','konyha':'Konyha','ivoviz':'Ivóvíz','etkezes':'Étkezés','szallas':'Szállás','kert':'Kert','parkolas':'Parkolás','ingyen_parkolas':'Ingyenes parkolás','akadalymentes':'Akadálymentes','akadalymentes_wc':'Akadálymentes mosdó','lift':'Lift','lepcso_nelkul':'Lépcső nélkül','kulon_bejarat':'Külön bejárat','tomegkozlekedes':'Tömegközlekedés','belatasmentes':'Belátásmentes','terem_osszenyithato':'Összenyitható terem',
 'rendszeres_berles':'Rendszeres bérlés','alkalmi_berles':'Alkalmi bérlés','hetvege':'Hétvége','este':'Este','nappali':'Nappal','berlesi_idosav':'Bérlési idősáv','berlesi_forma':'Bérlési forma','min_berles_perc':'Minimum bérlés (perc)','min_hetkoznap_perc':'Hétköznapi minimum (perc)','min_hetvege_perc':'Hétvégi minimum (perc)','hetvegi_oradij_ft':'Hétvégi óradíj (Ft)','kizarolagos_hasznalat':'Kizárólagos használat','online_foglalas':'Online foglalás a helyszínnél','tarolas':'Tárolás','takaritas':'Takarítás','ugralas_nagy_mozgas':'Nagy mozgás / ugrálás','felhasznalasi_korlat':'Használati korlátozás','ar_afa':'ÁFA','eloleg':'Előleg','lemondas':'Lemondás','kedvezmeny':'Kedvezmény'
}
def facts(r,skip=()):
    return ''.join(f'<div class="detail-fact"><dt>{esc(l)}</dt><dd>{esc(value(r,k))}</dd></div>' for k,l in labels.items() if k not in skip and text(r,k))
def chips(r): return ''.join(f'<span class="chip">{esc(l)}</span>' for k,l in labels.items() if text(r,k)=='igen')
def facts_block(r):
    f=facts(r)
    return '<dl class="detail-grid">'+f+'</dl>' if f else '<p class="muted">További igazolt adat még nem áll rendelkezésre.</p>'
def room(r):
    size=text(r,'alapterulet_m2') or text(r,'terulet_m2_lista')
    source=urls(r.get('forras'))
    return f'<article class="room"><div class="room-title"><h3>{esc(r["terem"])}</h3>{("<strong>"+esc(size)+" m²</strong>") if size else ""}</div>'+ (f'<p>{esc(r["foglalkozas_igazolt"])}</p>' if r.get('foglalkozas_igazolt') else '')+(f'<p><b>Közölt ár:</b> {esc(r.get("ar") or r.get("ar_reszletek") or price(r))}</p>' if any(r.get(k) for k in ['ar','ar_reszletek','oradij_min_ft','napidij_ft']) else '')+facts_block(r)+(''.join(link(u,'Terem forrása','maplink') for u in source))+'</article>'
index=(P/'index.html').read_text()
m=re.search(r'<script[^>]*id="photoData"[^>]*>(.*?)</script>',index,re.S)
photos=json.loads(m.group(1))['photos'] if m else []
# Reuse the exact approved visual design, with shared CSS rather than embedding fonts 305 times.
style=re.search(r'<style>(.*?)</style>',(P/sample['BMS-0092']).read_text(),re.S).group(1)
style+='\n.detail-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,160px),1fr));gap:8px;margin:12px 0}.detail-fact{padding:10px;border:1px solid var(--line);border-radius:8px;min-width:0}.detail-fact dt{font-size:13px;font-weight:600;color:var(--muted)}.detail-fact dd{margin:4px 0 0;overflow-wrap:anywhere;font-weight:600}.room h3,.price strong,.mobile-cta strong,.address,.fact strong,.tag,.source a{overflow-wrap:anywhere}.mobile-cta strong{font-size:15px;max-width:52%}.room-title{flex-wrap:wrap}.price strong{font-size:clamp(23px,3vw,34px)}.maplink{overflow-wrap:anywhere}.source details li{margin-bottom:8px}.related{display:flex;flex-wrap:wrap;gap:12px}.related a{color:var(--ink)}'
(P/'venue-profile.css').write_text(style)
for r in rows:
    name,city=esc(r['helyszin']),esc(r['varos'])
    precise=r['cim_pontossag'] in ('házszámos / pontosabb','pontosabb / forrás szerinti')
    address=(text(r,'cim') or text(r,'varos'))+(' · pontos cím egyeztetendő' if not precise else '')
    tags=[t.strip() for t in text(r,'foglalkozas').split(';') if t.strip()]
    desc=f'Nyilvánosan kínált terembérlés, {r["varos"]}. '+('Foglalkozások: '+', '.join(tags)+'.' if tags else 'A részletek egyeztetendők.')
    contact=urls(r['kapcsolat_forras']) or urls(r['berles_forras']); rental=urls(r['berles_forras'])
    assert contact and rental, r['id']
    cta=link(contact[0],'Érdeklődés a helyszínnél','cta')
    maplink=link('https://www.google.com/maps/search/?api=1&query='+urllib.parse.quote(r['helyszin']+' '+address),'Megnyitás a térképen','maplink') if precise else '<p class="muted">A pontos cím még egyeztetendő.</p>'
    taghtml=''.join(f'<span class="tag">{esc(t)}</span>' for t in tags)
    rs=r['rooms']
    top=[(str(len(rs)),'dokumentált terem')] if rs else []
    if text(r,'terulet_m2_lista'): top.append((text(r,'terulet_m2_lista')+' m²','közölt alapterület'))
    if text(r,'kapacitas_altalanos'): top.append((text(r,'kapacitas_altalanos'),'közölt befogadóképesség'))
    if text(r,'oradij_min_ft') or text(r,'napidij_ft'): top.append((price(r),'közölt díj'))
    factshtml=''.join(f'<div class="fact"><strong>{esc(a)}</strong><small>{esc(b)}</small></div>' for a,b in top[:3])
    gallery=''
    for p in photos:
        if p.get('venue_id')!=r['id'] or not urls(p.get('image')): continue
        observations=' '.join(o['value'] for o in p.get('observations',[]))
        gallery+=f'<figure class="photo"><div class="imageframe"><button type="button" class="photo-load" data-img="{esc(p["image"])}" data-alt="{esc(p["caption"])}">Külső fotó betöltése</button></div><figcaption><b>{esc(p["caption"])}</b><p>{esc(observations)}</p>{link(p["source"],"Eredeti galéria","maplink")}</figcaption></figure>'
    gallery=('<section class="section gallery"><h2>Teremfotók</h2><div class="photo-grid">'+gallery+'</div><p class="muted">A külső fotók engedélye nem igazolt. A képen látható eszközök aktuális elérhetősége egyeztetendő.</p></section>') if gallery else ''
    evidence=list(dict.fromkeys((u,e.get('ellenorzes','')) for e in r['evidence'] for u in urls(e.get('forras'))))
    sourcehtml=''.join(f'<li>{link(u,urllib.parse.urlparse(u).netloc)} · {esc(date)}</li>' for u,date in evidence)
    if not sourcehtml: sourcehtml=''.join(f'<li>{link(u,urllib.parse.urlparse(u).netloc)}</li>' for u in rental)
    pr=price(r); note=text(r,'ar_reszletek') or text(r,'ar')
    related=[x for x in rows if x['varos']==r['varos'] and x['id']!=r['id']][:4]
    rel=''.join(f'<a href="{paths[x["id"]]}">{esc(x["helyszin"])}</a>' for x in related)
    page=f'''<!doctype html><html lang="hu"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex,nofollow,noarchive"><title>{name} – terembérlés, {city} | BeMySpace</title><meta name="description" content="{esc(desc[:250])}"><meta property="og:title" content="{name} – terembérlés"><meta property="og:description" content="{esc(desc[:250])}"><link rel="stylesheet" href="venue-profile.css"></head>
<body><header><div class="bar"><a class="logo" href="./">BEMY<i>SPACE.</i></a><nav class="nav"><a href="./">Teremkereső</a><a href="#kapcsolat">Elérhetőség</a></nav></div></header>
<main class="wrap"><nav class="crumb" aria-label="Morzsamenü"><a href="./">Helyszínek</a> / {city} / {name}</nav><section class="hero"><p class="sub">Terembérlés · {city}</p><h1>{name}</h1><p class="address">{esc(address)}</p><p>{esc(desc)}</p><div class="tagrow">{taghtml}</div></section>
<div class="layout"><div class="main">{('<div class="facts">'+factshtml+'</div>') if factshtml else ''}{gallery}<section class="section"><h2>Bérelhető termek</h2>{''.join(room(x) for x in rs) if rs else '<p>A bérlési lehetőség nyilvános forrásban szerepel. A termek külön adatai még egyeztetendők.</p>'}{'' if gallery else '<p class="no-photo">A teremről még nincs ellenőrzött fotónk.</p>'}</section><section class="section"><h2>Felszereltség és adottságok</h2>{facts_block(r)}<div class="ask"><h3>Mit érdemes egyeztetni?</h3><ul><li>Szabad időpont és aktuális bérlési feltételek</li><li>A csoporthoz megfelelő berendezés és létszám</li><li>Az eszközök aktuális elérhetősége</li></ul></div></section>
<section class="section" id="kapcsolat"><h2>Helyszín és elérhetőség</h2><p>{esc(address)}</p>{maplink}{cta}<p>{' · '.join(link(u,'Hivatalos bérlési információ') for u in rental)}</p><p class="muted">A BeMySpace-en még nincs közvetlen foglalás.</p></section>
<section class="section source"><h2>Az adatlapról</h2><p>Nyilvános bérlési forrás alapján, a legutóbbi közzétételkori adatokból összeállított adatlap. Tulajdonos által még nem igazolt.</p><details><summary>Források és utolsó ellenőrzés</summary><p>{esc(r['ellenorzes'])}</p><ul>{sourcehtml}</ul></details></section></div>
<aside class="side"><section class="section price"><p class="muted">Terembérlés</p><strong>{esc(pr)}</strong><p>{esc(note)}</p><p class="muted">{esc(r['ar_statusz'])}. Az ár és feltételek aktualitása egyeztetendő.</p>{cta}<div class="status">Nyilvánosan kínált bérlés<br>Tulajdonosi megerősítésre vár.</div></section><section class="section claim"><h3>Te üzemelteted a helyszínt?</h3><p>Egészítsd ki majd saját fotókkal, árakkal és foglalási információkkal.</p><p class="muted">Az adatlap átvétele még előkészítés alatt áll.</p></section></aside></div>
<footer class="footer"><p>BeMySpace · nincs online foglalás.</p>{('<h3>További helyszínek a városban</h3><nav class="related" aria-label="További helyszínek">'+rel+'</nav>') if rel else ''}<p><a href="./">Vissza a teremkeresőhöz</a></p></footer></main>
<div class="mobile-cta"><strong>{esc(pr)}</strong>{link(contact[0],'Érdeklődés','cta')}</div><script>document.querySelectorAll('.photo-load').forEach(b=>b.addEventListener('click',()=>{{const box=b.parentElement,img=new Image();img.alt=b.dataset.alt;img.referrerPolicy='no-referrer';img.onload=()=>{{box.replaceChildren(img);box.style.padding='0'}};img.onerror=()=>{{b.textContent='A fotó nem tölthető be – nyisd meg a forrást'}};b.textContent='Betöltés…';img.src=b.dataset.img}}));</script></body></html>'''
    (P/paths[r['id']]).write_text(page)
# Keep existing modal, filters, compare and inquiry; add direct link to venue heading and modal.
manifest=json.dumps(paths,ensure_ascii=True,separators=(',',':'))
if 'const venueProfilePaths=' not in index:
    assert index.count('function card(c){')==1
    index=index.replace('function card(c){','const venueProfilePaths='+manifest+';\nfunction venueProfile(v){return venueProfilePaths[v.id]||""}\nfunction card(c){')
    before='<h3>\'+E(v.helyszin)+\'</h3>'
    after='<h3>\'+(venueProfile(v)?\'<a style="color:inherit;text-decoration:underline;text-underline-offset:3px" href="\'+E(venueProfile(v))+\'">\'+E(v.helyszin)+\'</a>\':E(v.helyszin))+\'</h3>'
    assert index.count(before)==1, 'Search heading changed'
    index=index.replace(before,after)
    before='<h2>\'+E(v.helyszin)+\'</h2><p class="muted">'
    after='<h2>\'+E(v.helyszin)+\'</h2>\'+(venueProfile(v)?\'<p><a href="\'+E(venueProfile(v))+\'">Önálló helyszínoldal</a></p>\':\'\')+\'<p class="muted">'
    assert index.count(before)==1, 'Detail heading changed'
    index=index.replace(before,after)
    (P/'index.html').write_text(index)
# Manifest is a build-only whitelist, not published.
(P/'profile-manifest.json').write_text(json.dumps(list(paths.values()),ensure_ascii=False))
for f in paths.values():
    t=(P/f).read_text()
    assert '<meta name="robots" content="noindex,nofollow,noarchive">' in t and '<h1>' in t, f
print(f'Generated {len(paths)} unique public noindex profiles ({len(photos)} source-linked photos); {sum(len(r["rooms"]) for r in rows)} rooms.')
