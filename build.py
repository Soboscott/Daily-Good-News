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
    if url.scheme != 'https' or not url.hostname or key in seen or not 0 <= age <= 7:
        raise ValueError(f'Check source or publication date for {day} story {i}')
    seen.add(key)
    if not isinstance(item['paragraphs'], list) or len(item['paragraphs']) < 2:
        raise ValueError('Each story needs at least two paragraphs')
    body = '</p><p>'.join(map(clean, item['paragraphs']))
    region, title, deck, link, credit, published, place = (
        clean(item[k]) for k in 'region headline deck url credit published place'.split())
    heading = f'<h2>{title}</h2><i>{deck}</i>'
    card = f'<a href="#story{i}"><b>{i:02} / {region}</b>{heading}<b>Read story →</b></a>'
    next_link = f'<a href="#story{i+1}">Next story →</a>' if i < total else '<a href="archive.html">Archive →</a>'
    home = '<a href="#top">← Front page</a>'
    story = f"""<article id="story{i}"><nav>{home}{region} · {i} of {total}</nav>
    {heading}<small>Original reporting · <a href="{link}" target="_blank" rel="noopener">{credit} ↗</a> · {published}</small>
    <p><b>{place}</b> — {body}</p><nav>{home}{next_link}</nav></article>"""
    return card, story

base = f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>{style}</style>"""
mast = '<header id="top"><a href="index.html">The Daily Good News</a></header>'
archive = []
for number, path in enumerate(issues, 1):
    day = date.fromisoformat(path.stem)
    stories = json.loads(path.read_text(encoding='utf8'))
    cards, articles = zip(*(render(s,i,len(stories),day) for i,s in enumerate(stories,1)))
    label = day.strftime('%A, %B %d, %Y')
    html = f"""{base}<title>The Daily Good News · {label}</title>{mast}
    <nav>№ {number} <span>{label}</span><a href="archive.html">Past editions ↗</a></nav>
    <main>{''.join(cards)}</main><footer>Because there’s still plenty of good in the world.</footer>
    {''.join(articles)}</html>"""
    (output/f'{day}.html').write_text(html,encoding='utf8')
    archive.insert(0,f'<p><a href="{day}.html"><b>{label}</b><br>{clean(stories[0]["headline"])} →</a></p>')
(output/'index.html').write_text(html,encoding='utf8')
(output/'archive.html').write_text(base+'<title>Past editions</title>'+mast+'<h2>Past editions</h2>'+''.join(archive)+'</html>',encoding='utf8')
