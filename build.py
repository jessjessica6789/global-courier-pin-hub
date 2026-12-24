#!/usr/bin/env python3
"""Static site builder: data.csv -> dist/.  Run `python build.py`; after deploy `python build.py --ping`."""
import csv, json, os, html, re, hashlib, random, math, urllib.request, datetime, sys

BASE = "https://global-courier-pin-hub.onrender.com"
SITE = "Global & India Courier Rate, Speed Post, PIN Code & Bank IFSC Calculator Hub"
KEY = "7eb957f3545445daae0adcbab99f28df"
WA = "919876543210"          # PLACEHOLDER: put your own number here
COUPON = "VIP150SHIP"
# Zero-rebuild sponsors: set this to a script you host elsewhere (e.g. a Cloudflare Worker).
SNIPPET_URL = os.environ.get("SNIPPET_URL", "/sponsor.js")
MAX_PAGES = int(os.environ.get("MAX_PAGES", "0"))   # 0 = all rows
PER_HUB = 500
TODAY = os.environ.get("BUILD_DATE") or datetime.date.today().isoformat()

# Calculator settings. Speed Post Parcel RETAIL, India Post tariff effective 01-08-2026, GST extra.
# Columns: local, within state, zone/metro, other states. Re-check on indiapost.gov.in.
RATES = {"slabs": [[500,28,76,82,90],[1000,48,101,137,143],[1500,60,130,182,228],[2000,87,178,254,319],
                   [3000,116,243,355,450],[4000,145,298,441,560],[5000,174,361,539,686]],
         "extraKg": [35,60,95,120], "maxG": 35000, "gst": 0.18,
         # Fill ONLY with rates you really get. None = "quoted on request".
         "express": None,   # e.g. {"base": 90, "perHalfKg": 45}
         "cod": None}       # e.g. {"min": 40, "pct": 2.0}
METROS = {"delhi","new delhi","mumbai","kolkata","chennai","bengaluru","bangalore","hyderabad","ahmedabad","pune"}
FIELDS = ("slug service origin_city origin_state origin_pin dest_city dest_state dest_pin locality landmark "
          "price_range turnaround ifsc_code sorting_hub phone whatsapp faq_q faq_a").split()

CSS = """:root{--bg:#fff;--fg:#14231c;--mut:#55665d;--line:#cbd8d0;--tint:#f1f7f3;color-scheme:light}
@media(prefers-color-scheme:dark){:root{--bg:#0f1713;--fg:#e8f1ec;--mut:#a3b5ab;--line:#31443a;--tint:#17241d;color-scheme:dark}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 system-ui,sans-serif;padding-bottom:84px}
main{max-width:720px;margin:auto;padding:14px}h1{font-size:1.5rem;line-height:1.25}h2{font-size:1.15rem;margin-top:28px}a{color:inherit}
.box{border:2px dashed var(--line);background:var(--tint);border-radius:6px;padding:12px;margin:14px 0}
input[type=range]{width:100%;accent-color:#16a34a}select{width:100%;padding:10px;font:inherit}
button,.btn{display:inline-block;background:#16a34a;color:#fff;border:0;border-radius:6px;padding:11px 14px;margin:4px 4px 4px 0;font:700 .95rem system-ui;text-decoration:none;cursor:pointer}
.wrap{overflow-x:auto}table{border-collapse:collapse;width:100%}td,th{border:1px solid var(--line);padding:7px;text-align:left}
.mut{color:var(--mut);font-size:.85rem}.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:8px;padding:0;list-style:none}
.grid a{display:block;border:1px solid var(--line);border-radius:6px;padding:9px}
.bar{position:fixed;left:0;right:0;bottom:0;display:flex;gap:8px;padding:8px 8px calc(8px + env(safe-area-inset-bottom));background:var(--bg);border-top:1px solid var(--line)}
.bar a{flex:1;text-align:center;margin:0}@media print{.bar,button,.btn,#empire-sponsor-slot{display:none}}"""

JS = r"""(function(){
var R=__RATES__,B=document.body,D=B.dataset,$=function(i){return document.getElementById(i)};
function iso(d){return d.getFullYear()+'-'+('0'+(d.getMonth()+1)).slice(-2)+'-'+('0'+d.getDate()).slice(-2)}
// Quote date is today's date; the data/build date stays as published.
var now=new Date();document.querySelectorAll('.today').forEach(function(e){e.textContent=now.toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric'})});
function post(g){var z=+D.zone,s=R.slabs,i;if(g>R.maxG)return null;for(i=0;i<s.length;i++)if(g<=s[i][0])return s[i][z+1];
 return s[s.length-1][z+1]+Math.ceil((g-5000)/1000)*R.extraKg[z]}
function rs(n){return '\u20b9'+Math.round(n)}
function calc(){if(!$('wt'))return;var g=+$('wt').value,c=+$('cod').value,p=post(g);
 $('wv').textContent=g<1000?g+' g':(g/1000).toFixed(1)+' kg';$('cv').textContent=rs(c);
 $('sp').textContent=p===null?'Above the 35 kg limit: split the parcel':rs(p*(1+R.gst))+' incl. GST (estimate)';
 $('ex').textContent=R.express?rs((R.express.base+Math.ceil(g/500)*R.express.perHalfKg)*(1+R.gst))+' (estimate)':'Quoted on request';
 $('cf').textContent=!c?'No COD':R.cod?rs(Math.max(R.cod.min,c*R.cod.pct/100)):'Quoted at booking'}
function msg(){var t='Pickup request: '+(D.service||'courier')+' | '+(D.locality||'')+' PIN '+(D.pincode||'');
 if($('wt'))t+=' | Weight '+$('wv').textContent+' | COD '+$('cv').textContent+' | Urgency: '+$('urg').value;
 return t+' | Code '+window.EMPIRE_COUPON+' | '+location.href}
window.updateLead=function(){var u='https://wa.me/'+window.EMPIRE_ACTIVE_WA+'?text='+encodeURIComponent(msg());
 document.querySelectorAll('.wa').forEach(function(a){a.href=u});
 document.querySelectorAll('.tel').forEach(function(a){a.href='tel:+'+String(window.EMPIRE_ACTIVE_PHONE).replace(/\D/g,'')});
 document.querySelectorAll('.coupon').forEach(function(e){e.textContent=window.EMPIRE_COUPON})};
var original=$('empire-sponsor-slot')?$('empire-sponsor-slot').innerHTML:'';
window.applyEmpire=function(){var C=window.EMPIRE_CONFIG||{},o=Object.assign({},(C.byService||{})[D.service],(C.byLocality||{})[D.locality],(C.bySlug||{})[D.slug]);
 window.EMPIRE_ACTIVE_WA=o.wa||D.defaultWa;window.EMPIRE_ACTIVE_PHONE=o.phone||D.phone||D.defaultWa;window.EMPIRE_COUPON=o.coupon||'__COUPON__';
 var s=$('empire-sponsor-slot');if(s){s.innerHTML=original;if(o.name){s.textContent='Sponsored: '+o.name+(o.text?' \u2013 '+o.text:'')}}
 var l=$('live');if(l){var a=[];if(o.slots)a.push('Pickup slots open today, as reported by the partner: '+o.slots);
  if(o.was&&o.now){l.innerHTML='';var del=document.createElement('del');del.textContent=rs(o.was);l.append(del,' '+rs(o.now)+' partner price. ')}else l.textContent='';l.append(a.join(' '))}
 window.updateLead()};
document.addEventListener('input',function(){calc();window.updateLead()});
document.addEventListener('click',function(e){var t=e.target.closest('[data-act]');if(!t)return;var a=t.dataset.act;
 if(a==='copy'){navigator.clipboard.writeText(t.dataset.v).then(function(){t.textContent='Copied'})}
 if(a==='print')print();
 if(a==='share')window.open('https://wa.me/?text='+encodeURIComponent(document.title+' '+location.href),'_blank');
 if(a==='unlock'){window.open('https://wa.me/?text='+encodeURIComponent('Courier rate check karein: '+location.href),'_blank');
  setTimeout(function(){$('vip').hidden=false},2500)}});
calc();window.applyEmpire();
})();"""

SPONSOR = """// Edit, then host at SNIPPET_URL. Only enter real offers, prices and slot counts.
window.EMPIRE_CONFIG = {
  byService:  { /* "Speed Post": {name: "Partner name", wa: "91XXXXXXXXXX"} */ },
  byLocality: { /* "Vijay Nagar": {name: "Partner", wa: "91...", phone: "91...", coupon: "CODE"} */ },
  bySlug:     { /* "my-route-slug": {name: "Partner", text: "Free pickup", slots: 4, was: 400, now: 250} */ }
};
if (window.applyEmpire) window.applyEmpire();
"""

def e(s): return html.escape(str(s or ""), quote=True)
def slugify(s): return re.sub(r"[^a-z0-9]+", "-", str(s or "").lower()).strip("-")
def digits(s): return re.sub(r"\D", "", str(s or ""))

def write(path, text):
    full = os.path.join("dist", path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f: f.write(text)

def page(path, title, desc, body, graph, attrs=None):
    url = BASE + "/" + path
    ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False).replace("<", "\\u003c")
    a = {"default-wa": WA, **(attrs or {})}
    at = " ".join(f'data-{k}="{e(v)}"' for k, v in a.items())
    write(path + "index.html", f"""<!doctype html><html lang="en-IN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><title>{e(title)}</title>
<meta name="description" content="{e(desc)}"><link rel="canonical" href="{url}"><link rel="stylesheet" href="/assets/app.css">
<script type="application/ld+json">{ld}</script></head><body {at}><main>{body}
<p class="mut">Independent information service, not affiliated with India Post, Delhivery, Blue Dart or any bank. Confirm rates, PIN and IFSC with the provider before booking or paying.</p></main>
<div class="bar"><a class="btn tel" href="tel:+{WA}">Call</a><a class="btn wa" href="https://wa.me/{WA}">WhatsApp</a></div>
<script defer src="{e(SNIPPET_URL)}"></script><script defer src="/assets/app.js"></script></body></html>""")

def crumbs(*items):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": BASE + "/" + p} for i, (n, p) in enumerate(items)]}

def links(items):
    return '<ul class="grid">' + "".join(f'<li><a href="/{p}">{e(n)}</a></li>' for n, p in items) + "</ul>"

def route_page(r, related):
    s, city, pin, svc = r["slug"], r["dest_city"], r["dest_pin"], r["service"]
    path = s + "/"
    same = r["origin_city"].lower() == city.lower()
    zone = 0 if same else 1 if r["origin_state"].lower() == r["dest_state"].lower() else \
        2 if {r["origin_city"].lower(), city.lower()} <= METROS else 3
    title = f'{svc}: {r["origin_city"]} to {city} {pin} rate'
    answer = (f'{svc} from {r["origin_city"]} to {r["locality"]}, {city} (PIN {pin}): listed price {r["price_range"]}, '
              f'turnaround {r["turnaround"]}, sorting hub {r["sorting_hub"]}, bank IFSC {r["ifsc_code"]}. Confirm before booking.')
    city_path = f'city/{slugify(city)}/'
    graph = [crumbs(("Home", ""), (city, city_path), (title, path)),
             {"@type": "Service", "name": title, "serviceType": svc, "areaServed": f"{city} {pin}"},
             {"@type": "WebPage", "url": f"{BASE}/{path}", "name": title, "dateModified": TODAY}]
    faq = ""
    if r["faq_q"] and r["faq_a"]:
        graph.append({"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": r["faq_q"],
                      "acceptedAnswer": {"@type": "Answer", "text": r["faq_a"]}}]})
        faq = f'<h2>{e(r["faq_q"])}</h2><p>{e(r["faq_a"])}</p>'
    body = f"""<p><a href="/">Home</a> / <a href="/{city_path}">{e(city)}</a></p>
<div id="empire-sponsor-slot"><div class="box"><b>⚠️ ONLY 1 EXCLUSIVE SPOT LEFT FOR {e(city.upper())}</b><br>
Local courier franchise / logistics partner: is page par apna number lagayein.<br>
<a href="https://wa.me/{WA}?text={e('Partner enquiry ' + city)}">Claim this city</a></div></div>
<h1>{e(title)}</h1><div class="box">{e(answer)}</div>
<p class="mut">Page data published {TODAY}. Quote date: <span class="today">{TODAY}</span></p>
<div class="box"><label>Weight <b id="wv"></b><input id="wt" type="range" min="100" max="50000" step="100" value="500"></label>
<label>COD value <b id="cv"></b><input id="cod" type="range" min="0" max="50000" step="100" value="0"></label>
<p>Speed Post Parcel: <b id="sp">enable JavaScript</b><br>Express air: <b id="ex"></b><br>COD charge: <b id="cf"></b></p>
<label>Pickup urgency<select id="urg"><option>Today</option><option>Tomorrow</option><option>This week</option></select></label>
<p id="live"></p><a class="btn wa" href="https://wa.me/{WA}">Send pickup request</a></div>
<button data-act="copy" data-v="{e(pin)}">Copy PIN</button><button data-act="copy" data-v="{e(r['ifsc_code'])}">Copy IFSC</button>
<button data-act="print">Print PDF quote</button><button data-act="share">Share on WhatsApp</button>
<div class="box">₹150 off bulk pickup + free COD account setup.<br>WhatsApp group mein share karein, coupon unlock hoga.<br>
<button data-act="unlock">Share to unlock</button><b id="vip" class="coupon" hidden>{COUPON}</b></div>
<h2>Pickup request or counter visit?</h2><div class="wrap"><table><tr><th></th><th>Pickup request</th><th>Walk-in counter</th></tr>
<tr><td>Travel</td><td>Ask for collection, subject to availability</td><td>You carry the parcel</td></tr>
<tr><td>Price</td><td>Confirmed on WhatsApp</td><td>Published counter tariff</td></tr></table></div>
<p class="mut">Near {e(r['landmark'])}.</p>{faq}<h2>Related routes</h2>{links(related)}"""
    page(path, title, answer[:160], body, graph, {"slug": s, "locality": r["locality"], "service": svc,
         "pincode": pin, "landmark": r["landmark"], "zone": zone, "phone": digits(r["phone"]),
         "default-wa": digits(r["whatsapp"]) or WA})

def hub(prefix, heading, items, urls):
    n = max(1, math.ceil(len(items) / PER_HUB))
    for i in range(n):
        path = prefix if i == 0 else f"{prefix}page-{i+1}/"
        nav = links([(f"Page {j+1}", prefix if j == 0 else f"{prefix}page-{j+1}/") for j in range(n)]) if n > 1 else ""
        t = heading + (f" (page {i+1})" if i else "")
        page(path, t, t, f'<p><a href="/">Home</a></p><h1>{e(t)}</h1>{links(items[i*PER_HUB:(i+1)*PER_HUB])}{nav}',
             [crumbs(("Home", ""), (heading, path))])
        urls.append(path)

def load():
    rows, seen = [], set()
    with open("data.csv", encoding="utf-8-sig", newline="") as f:
        rd = csv.DictReader(f)
        missing = set(FIELDS) - set(rd.fieldnames or [])
        if missing: sys.exit(f"data.csv is missing columns: {sorted(missing)}")
        for raw in rd:
            r = {k: (raw.get(k) or "").strip() for k in FIELDS}
            s = slugify(r["slug"])[:150]
            if not s or s in seen or s in ("city", "pincode", "pincodes", "assets") or not r["dest_city"]: continue
            seen.add(s); r["slug"] = s; rows.append(r)
            if MAX_PAGES and len(rows) >= MAX_PAGES: break
    return rows

def ping():
    try:
        live = urllib.request.urlopen(f"{BASE}/{KEY}.txt", timeout=10).read().decode().strip()
        if live != KEY: raise ValueError("key file not live yet")
        urls = []
        for fn in sorted(os.listdir("dist")):
            if re.match(r"sitemap-\d+\.xml$", fn):
                with open("dist/" + fn, encoding="utf-8") as f: urls += re.findall(r"<loc>(.*?)</loc>", f.read())
        for i in range(0, len(urls), 10000):
            data = json.dumps({"host": BASE.split("//")[1], "key": KEY, "keyLocation": f"{BASE}/{KEY}.txt",
                               "urlList": urls[i:i+10000]}).encode()
            req = urllib.request.Request("https://api.indexnow.org/indexnow", data, {"Content-Type": "application/json"})
            print("IndexNow", urllib.request.urlopen(req, timeout=30).status)
    except Exception as ex:
        print("IndexNow skipped:", ex, "- run `python build.py --ping` after the site is live")

def main():
    rows = load()
    by_city, by_pin, by_state, names = {}, {}, {}, {}
    for i, r in enumerate(rows):
        c = slugify(r["dest_city"]) or "other"
        by_city.setdefault(c, []).append(i); names[c] = r["dest_city"]
        by_state.setdefault(r["dest_state"], {})[c] = 1
        if digits(r["dest_pin"]): by_pin.setdefault(digits(r["dest_pin"]), []).append(i)
    state_cities = {k: list(v) for k, v in by_state.items()}
    all_cities = list(by_city)
    label = lambda j: (f'{rows[j]["service"]}: {rows[j]["origin_city"]} to {rows[j]["locality"]}', rows[j]["slug"] + "/")

    def pick(rng, pool, k, skip):   # sampling stays fast on very large pools
        got = [x for x in rng.sample(pool, min(k + 4, len(pool))) if x not in skip]
        return got[:k]

    urls = [""]
    for i, r in enumerate(rows):
        rng = random.Random(r["slug"])
        c = slugify(r["dest_city"]) or "other"
        pool = by_pin.get(digits(r["dest_pin"]), [])
        if len(pool) < 4: pool = by_city[c]
        near = pick(rng, state_cities[r["dest_state"]], 3, {c})
        near += pick(rng, all_cities, 3 - len(near), {c, *near}) if len(near) < 3 else []
        related = [label(j) for j in pick(rng, pool, 3, {i})] + [label(rng.choice(by_city[n])) for n in near]
        route_page(r, related)
        urls.append(r["slug"] + "/")
        if i and i % 10000 == 0: print(i, "pages", flush=True)

    for c, ids in by_city.items(): hub(f"city/{c}/", f"Courier rates to {names[c]}", [label(j) for j in ids], urls)
    for p, ids in by_pin.items(): hub(f"pincode/{p}/", f"PIN {p} courier routes", [label(j) for j in ids], urls)
    hub("pincodes/", "All PIN codes", [(p, f"pincode/{p}/") for p in sorted(by_pin)], urls)
    cities = links([(names[c], f"city/{c}/") for c in sorted(by_city)])
    top = links([(p, f"pincode/{p}/") for p in sorted(by_pin, key=lambda p: -len(by_pin[p]))[:60]])
    page("", SITE, "Courier rate estimates, PIN codes and IFSC by city.",
         f'<h1>{e(SITE)}</h1><h2>Cities</h2>{cities}<h2>PIN codes</h2>{top}<p><a href="/pincodes/">All PIN codes</a></p>',
         [{"@type": "WebSite", "name": SITE, "url": BASE + "/", "dateModified": TODAY}])

    ns = 'xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"'
    n = math.ceil(len(urls) / 10000)
    for i in range(n):
        write(f"sitemap-{i+1}.xml", f'<?xml version="1.0" encoding="UTF-8"?><urlset {ns}>' + "".join(
            f"<url><loc>{BASE}/{u}</loc><lastmod>{TODAY}</lastmod></url>" for u in urls[i*10000:(i+1)*10000]) + "</urlset>")
    write("sitemap-index.xml", f'<?xml version="1.0" encoding="UTF-8"?><sitemapindex {ns}>' + "".join(
        f"<sitemap><loc>{BASE}/sitemap-{i+1}.xml</loc><lastmod>{TODAY}</lastmod></sitemap>" for i in range(n)) + "</sitemapindex>")
    write("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap-index.xml\n")
    write("_headers", "/assets/*\n  Cache-Control: public, max-age=86400\n/*\n  X-Content-Type-Options: nosniff\n")
    write(KEY + ".txt", KEY)
    write("assets/app.css", CSS)
    write("assets/app.js", JS.replace("__RATES__", json.dumps(RATES)).replace("__COUPON__", COUPON))
    write("sponsor.js", SPONSOR)
    print(f"Done: {len(rows)} routes, {len(urls)} URLs, {n} sitemaps")
    ping()

if __name__ == "__main__":
    ping() if "--ping" in sys.argv else main()

# GOOGLE_SEARCH_CONSOLE_ALL_PAGES
from pathlib import Path as _GSCPath

_gsc_tag = '<meta name="google-site-verification" content="bNEd929pKWnv3eiyLRpK56n4W0SSEIggL_geAzB2jk4">'
_gsc_total = 0
_gsc_skipped = 0

for _gsc_file in _GSCPath("dist").rglob("*.html"):
    try:
        _gsc_html = _gsc_file.read_text(encoding="utf-8")
        if _gsc_tag not in _gsc_html:
            _gsc_head = _gsc_html.lower().find("<head")
            if _gsc_head < 0:
                _gsc_skipped += 1
                continue
            _gsc_end = _gsc_html.find(">", _gsc_head)
            if _gsc_end < 0:
                _gsc_skipped += 1
                continue
            _gsc_html = _gsc_html[:_gsc_end + 1] + "\\n" + _gsc_tag + _gsc_html[_gsc_end + 1:]
            _gsc_file.write_text(_gsc_html, encoding="utf-8")
        _gsc_total += 1
    except Exception as _gsc_error:
        print("GSC error:", _gsc_file, _gsc_error)

print("Google verification pages:", _gsc_total)
print("Pages without head:", _gsc_skipped)
