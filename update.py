import json, html, re, urllib.request, xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlparse
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone

ROOT=Path(__file__).resolve().parent
SITE=ROOT/'site'
SITE.mkdir(exist_ok=True)
FEEDS=[('Хабр','https://habr.com/ru/rss/news/?fl=ru'),('3DNews','https://3dnews.ru/news/rss/'),('OpenNET','https://www.opennet.ru/opennews/opennews_all_utf.rss')]
CATS={'ИИ':['искусственн','нейросет','chatgpt','нейрон',' llm','openai','gemini',' ии ','claude'],
'Гаджеты':['смартфон','телефон','samsung','iphone','планшет','android','гаджет'],
'Компьютеры':['процессор','видеокарт','компьютер','windows','linux','ноутбук','amd','intel','nvidia'],
'Игры':['игр','playstation','xbox','nintendo','steam'],
'Космос':['космос','спутник','ракет','марс','nasa'],
'Наука':['наук','учёны','учены','исследован','квант']}
def category(t):
    s=' '+t.lower()+' '
    return next((k for k,words in CATS.items() if any(w in s for w in words)), 'Технологии')
def clean(s):
    return ' '.join(html.unescape(re.sub(r'<[^>]+>',' ',s or '')).split())
def date(s):
    try:
        d=parsedate_to_datetime(s)
        return d.astimezone(timezone.utc).isoformat()
    except Exception: return datetime.now(timezone.utc).isoformat()
def esc(s): return html.escape(str(s),quote=True)
def valid(u):
    p=urlparse(u)
    return p.scheme in ('http','https') and bool(p.netloc)
db=ROOT/'news.json'
try: items=json.loads(db.read_text(encoding='utf-8'))
except FileNotFoundError: items=[]
seen={x['url'] for x in items}
success=0
for name,url in FEEDS:
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'TechnoMir-RSS/1.0'})
        with urllib.request.urlopen(req,timeout=25) as r: data=r.read(8_000_000)
        root=ET.fromstring(data)
        nodes=root.findall('.//item')
        if not nodes: raise ValueError('No RSS items')
        success+=1
        for n in nodes:
            title=clean(n.findtext('title'))
            link=(n.findtext('link') or '').strip()
            if not title or not valid(link) or link in seen: continue
            items.append({'title':title,'url':link,'source':name,'category':category(title),'date':date(n.findtext('pubDate') or '')})
            seen.add(link)
    except Exception as e: print(name, type(e).__name__, str(e))
if not success: raise SystemExit('No feeds available; existing site preserved.')
items.sort(key=lambda x:x['date'],reverse=True)
items=items[:1000]
db.write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding='utf-8')
cards=[]
for x in items:
    cards.append('<article class="card" data-cat="'+esc(x['category'])+'"><div class="meta">'+esc(x['category'])+' · '+esc(x['source'])+' · '+esc(x['date'][:10])+'</div><h2><a href="'+esc(x['url'])+'" target="_blank" rel="noopener noreferrer">'+esc(x['title'])+'</a></h2><p>Источник: '+esc(x['source'])+' · <a href="'+esc(x['url'])+'" target="_blank" rel="noopener noreferrer">Читать оригинал ↗</a></p></article>')
cats=['Все']+list(CATS)+['Технологии']
buttons=''.join('<button class="filter" data-filter="'+esc(c)+'">'+esc(c)+'</button>' for c in cats)
page=ROOT.joinpath('template.html').read_text(encoding='utf-8').replace('@@CARDS@@','\n'.join(cards)).replace('@@FILTERS@@',buttons).replace('@@DATE@@',datetime.now(timezone.utc).strftime('%d.%m.%Y %H:%M UTC'))
(SITE/'index.html').write_text(page,encoding='utf-8')
