"""Fetch public RSS/Atom headline metadata. Preserve previous data on source failure."""
import datetime as dt
import email.utils
import html
import re
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from catalog import ROOT, read, write, now
FEEDS = {
 'Quanta · Computer science': ('https://www.quantamagazine.org/computer-science/feed/', 'Journalism'),
 'Computational Complexity': ('https://blog.computationalcomplexity.org/feeds/posts/default', 'Research commentary'),
 'Google DeepMind': ('https://deepmind.google/blog/rss.xml', 'Lab announcement'),
 'OpenAI': ('https://openai.com/news/rss.xml', 'Lab announcement'),
}
RELEVANT = re.compile(r'algorithm|mathemat|theorem|proof|complexity|graph|optimiza|optimisa|formaliz|formalis|lean\b|reasoning|scientific discovery|alph[a-z]+|combinator|computer science|matrix|computational|conjecture',re.I)
LAB_RELEVANT = re.compile(r'algorithm|mathemat|theorem|proof|complexity theory|formaliz|formalis|\blean\b|scientific discovery|alphaproof|alphaevolve|alphatensor|combinator|quantum|conjecture|reasoning benchmark',re.I)
def news_relevant(item):
 return item.get('kind')!='Lab announcement' or bool(LAB_RELEVANT.search(item.get('title','')))
def txt(el, name):
 for ch in el:
  if ch.tag.rsplit('}',1)[-1] == name:return ''.join(ch.itertext()).strip()
 return ''
def date(s):
 try: d=dt.datetime.fromisoformat(s.replace('Z','+00:00'))
 except ValueError:
  try:d=email.utils.parsedate_to_datetime(s)
  except (ValueError,TypeError,OverflowError):return ''
 if d.tzinfo is None:d=d.replace(tzinfo=dt.timezone.utc)
 return d.astimezone(dt.timezone.utc).isoformat(timespec='seconds')
def parse(data,source,kind):
 root=ET.fromstring(data);out=[]
 for e in root.iter():
  if e.tag.rsplit('}',1)[-1] not in ('item','entry'):continue
  title=html.unescape(txt(e,'title'));url=txt(e,'link')
  for ch in e:
   if ch.tag.rsplit('}',1)[-1]=='link' and ch.get('rel','alternate')=='alternate' and ch.get('href'):url=ch.get('href');break
  if not title or urllib.parse.urlsplit(url).scheme not in ('http','https'):continue
  if kind=='Lab announcement' and not news_relevant({'kind':kind,'title':title}):continue
  out.append(dict(title=title[:300],url=url,source=source,kind=kind,date=date(txt(e,'published') or txt(e,'pubDate') or txt(e,'updated')),origin='RSS/Atom'))
 return out

def refresh():
 path=ROOT/'data/news.json'; old=read(path,{'items':[],'feeds':[]}); entries={x['url']:x for x in old['items']};report=[]
 for source,(url,kind) in FEEDS.items():
  try:
   req=urllib.request.Request(url,headers={'User-Agent':'TheoryAtlas/5 (public research headline index)','Accept':'application/rss+xml, application/atom+xml, application/xml, text/xml, */*'})
   with urllib.request.urlopen(req,timeout=20) as res: data=res.read(5_000_001)
   if len(data)>5_000_000:raise ValueError('Feed exceeds 5 MB')
   items=parse(data,source,kind)
   entries.update({x['url']:x for x in items});report.append(dict(source=source,state='ok',count=len(items),url=url))
  except Exception as e:report.append(dict(source=source,state='error',error=str(e)[:250],url=url))
  print(report[-1])
 out=sorted(entries.values(),key=lambda x:x.get('date',''),reverse=True)[:400]
 write(path,dict(items=out,feeds=report,lastAttempt=now()))
if __name__=='__main__':refresh()
