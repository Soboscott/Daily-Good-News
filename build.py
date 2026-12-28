"""Render a newspaper from dated JSON files. Only standard Python is needed."""
from datetime import date
from html import escape
import json
from pathlib import Path
from urllib.parse import urlsplit

output = Path('site')
output.mkdir(exist_ok=True)
style = Path('style.css').read_text()
issues = sorted(Path('editions').glob('*.json'))
seen = set()

def clean(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('Expected nonempty text')
    return escape(value.strip())

def render(item, i, total, day):
    url = urlsplit(item['url'])
    key = (url.hostname, url.path.rstrip('/'))
    age = (day - date.fromisoformat(item['published'])).days
    # The inaugural issue includes one clearly dated look back at the Pachaug report.
    retrospective = (day.isoformat() == '2026-12-28' and item['url'] == 'https://www.wfsb.com/2026/12/16/hikers-report-possible-bigfoot-sighting-pachaug-state-forest/')
    if url.scheme != 'https' or not url.hostname or key in seen or not 0 <= age <= (12 if retrospective else 7):
        raise ValueError(f'Check source or publication date for {day} story {i}')
    seen.add(key)
    if not isinstance(item['paragraphs'], list) or not 4 <= len(item['paragraphs']) <= 6:
        raise ValueError('Each story needs four to six paragraphs')
    body = '</p><p>'.join(map(clean, item['paragraphs']))
    region, title, deck, link, credit, published, place = (
        clean(item[k]) for k in 'region headline deck url credit published place'.split())
    filename = item.get('image', 'panel-5.webp')
    if not re.fullmatch(r'[a-z0-9-]+\.webp', filename) or not (Path('art')/filename).is_file():
        raise ValueError(f'Missing illustration for {day} story {i}')
    alt = clean(item.get('alt', 'Neighbors share fresh vegetables'))
    image = f'<img src="art/{filename}" width="621" height="412" alt="{alt}">'
    tag = f'<b>{region}</b>'
    card = f"""<a class="card" href="#story{i}">{image}<div>{tag}
        <h2>{title}</h2><p>{deck}</p><strong>Read story &nbsp; →</strong></div></a>"""
    home = '<a href="#top">← Front page</a>'
    following = f'<a href="#story{i+1}">Next story →</a>' if i < total else '<a href="archive.html">Past editions →</a>'
    article = f"""<article id="story{i}"><nav>{home}<span>{i} of {total}</span>{following}</nav>
        {tag}<h1>{title}</h1><p class="deck">{deck}</p>
        <small>Original reporting · <a href="{link}" target="_blank" rel="noopener">{credit} ↗</a> · {published}</small>
        <figure>{image}<figcaption>AI-generated editorial illustration</figcaption></figure>
        <p><b>{place}</b> — {body}</p><nav>{home}{following}</nav></article>"""
    return card, article

import re
from shutil import copytree
copytree('art',output/'art',dirs_exist_ok=True)
base = f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>{style}</style>"""
mast = """<header><a class="brand" href="index.html"><svg viewBox="0 0 60 46" aria-hidden="true">
<path fill="#ffac39" d="M10 35a20 20 0 0 1 40 0Z"/>
<path stroke="#ed642e" stroke-linecap="round" stroke-width="4" d="M30 3v6M4 33h1M55 33h1M10 12l4 5M50 12l-4 5M4 22l4 2M56 22l-4 2M5 36h50M16 43h28"/></svg>
The Daily Good News</a><a class="pill" href="archive.html">Past editions &nbsp; ↗</a></header>"""
archive = []
for number, path in enumerate(issues, 1):
    day = date.fromisoformat(path.stem)
    stories = json.loads(path.read_text(encoding='utf8'))
    cards, articles = zip(*(render(s,i,len(stories),day) for i,s in enumerate(stories,1)))
    label = day.strftime('%A, %B %d, %Y')
    html = f"""{base}<title>The Daily Good News · {label}</title><body id="top">{mast}
    <main><nav><span>{label}</span><b>Morning edition &nbsp; № {number:02}</b></nav>
    {cards[0]}<h3>More good news</h3><section>{''.join(cards[1:])}</section></main>
    {''.join(articles)}<footer>Because there’s still plenty of good in the world.<br>
    <small>Original summaries · AI-generated illustrations</small></footer></body></html>"""
    (output/f'{day}.html').write_text(html,encoding='utf8')
    archive.insert(0,f'<a class="entry" href="{day}.html"><b>{label}</b><h2>{clean(stories[0]["headline"])} →</h2></a>')
(output/'index.html').write_text(html,encoding='utf8')
(output/'archive.html').write_text(base+'<title>Past editions</title><body>'+mast+'<nav><a href="index.html">← Latest edition</a></nav><h1>Past editions</h1>'+''.join(archive)+'</body></html>',encoding='utf8')
