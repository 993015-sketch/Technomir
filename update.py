#!/usr/bin/env python3
"""Fetch public technology RSS feeds and publish a compact news index."""
import json, re, time, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

FEEDS = [
    ("The Verge", "https://www.theverge.com/rss/index.xml", "Технологии"),
    ("Ars Technica", "https://feeds.arstechnica.com/arstechnica/index", "Технологии"),
    ("NASA", "https://www.nasa.gov/feed/", "Космос"),
    ("MIT Technology Review", "https://www.technologyreview.com/feed/", "Наука"),
    ("Android Authority", "https://www.androidauthority.com/feed/", "Смартфоны"),
    ("TechCrunch", "https://techcrunch.com/feed/", "ИИ"),
]
KEYWORDS = {
    "Смартфоны": ["iphone", "android", "samsung", "google pixel", "smartphone", "phone", "смартфон"],
    "ИИ": ["ai", "artificial intelligence", "openai", "chatgpt", "model", "нейросет", "искусственн"],
    "Компьютеры": ["laptop", "pc", "chip", "processor", "windows", "macbook", "компьютер", "процессор"],
    "Космос": ["nasa", "space", "moon", "mars", "rocket", "космос", "луна", "марс"],
    "Наука": ["research", "science", "study", "scientist", "исследован", "ученые", "наук"],
}
def clean(text):
    text = re.sub(r"<[^>]+>", " ", text or "")
    text = re.sub(r"<!\[CDATA\[(.*?)\]\]>", r"\1", text)
    text = re.sub(r"&(?:nbsp|amp|quot|apos|lt|gt);", " ", text)
    return re.sub(r"\s+", " ", text).strip()
def category(title, summary, default):
    hay = (title + " " + summary).lower()
    for cat, words in KEYWORDS.items():
        if any(w in hay for w in words): return cat
    return default
def parse_feed(source, url, default):
    req = urllib.request.Request(url, headers={"User-Agent":"TechnoMirNewsBot/1.0 (+https://github.com)"})
    with urllib.request.urlopen(req, timeout=25) as response: raw = response.read()
    root = ET.fromstring(raw); found=[]
    for node in root.findall('.//item')[:30]:
        title=clean(node.findtext('title')); link=clean(node.findtext('link'))
        desc=clean(node.findtext('description'))
        pub=clean(node.findtext('pubDate'))
        if title and link.startswith('http'):
            found.append({"title":title,"url":link,"summary":desc[:360],"source":source,"category":category(title,desc,default),"date":pub})
    # Atom feeds
    ns={'a':'http://www.w3.org/2005/Atom'}
    for node in root.findall('.//a:entry',ns)[:30]:
        title=clean(node.findtext('a:title',default='',namespaces=ns)); summary=clean(node.findtext('a:summary',default='',namespaces=ns) or node.findtext('a:content',default='',namespaces=ns))
        linknode=node.find('a:link',ns); link=linknode.attrib.get('href','') if linknode is not None else ''
        pub=clean(node.findtext('a:published',default='',namespaces=ns) or node.findtext('a:updated',default='',namespaces=ns))
        if title and link.startswith('http'):
            found.append({"title":title,"url":link,"summary":summary[:360],"source":source,"category":category(title,summary,default),"date":pub})
    return found

def main():
    all_items=[]
    for source,url,cat in FEEDS:
        try:
            got=parse_feed(source,url,cat); print(f"{source}: {len(got)}")
            all_items.extend(got)
        except Exception as exc: print(f"WARN {source}: {exc}")
        time.sleep(1)
    unique={}
    for item in all_items: unique[item['url']]=item
    items=list(unique.values())
    items.sort(key=lambda x:x.get('date',''),reverse=True)
    payload={"updated":datetime.now(timezone.utc).isoformat(),"items":items[:100]}
    with open('news.json','w',encoding='utf-8') as f: json.dump(payload,f,ensure_ascii=False,indent=2)
    print(f"Wrote {len(payload['items'])} items")
if __name__=='__main__': main()
