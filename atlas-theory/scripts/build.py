from catalog import *
from intelligence import attach
from news import news_relevant
import argparse
ap=argparse.ArgumentParser();ap.add_argument('--preview-limit',type=int,default=0);args=ap.parse_args()
out=ROOT/'public';out.mkdir(exist_ok=True)
data=build_catalog();print(f'Loaded {len(data["papers"])} records',flush=True)
if args.preview_limit:
 curated=[p for p in data['papers'] if p['claims'] or 'Seed' in p['sources'] or 'Original catalogue' in p['sources']]
 chosen={p['id']:p for p in curated+data['papers'][:args.preview_limit]};data['papers']=list(chosen.values());data['edges']=[e for e in data['edges'] if e['from'] in chosen and e['to'] in chosen]
cache=read(ROOT/'data/intelligence.json',{})
metadata_cache=read(ROOT/'data/paper-metadata.json',{})
review=read(ROOT/'data/reviewed-abstracts.json',{})
import hashlib
if metadata_cache.get('reviewHash')!=hashlib.sha256(json.dumps(review,sort_keys=True).encode()).hexdigest():metadata_cache={}
# Process the catalogue in bounded chunks with visible progress.
from collections import Counter
counts=Counter(); metadata={}
for start in range(0,len(data['papers']),500):
 part=attach({'papers':data['papers'][start:start+500]},cache,metadata_cache,review);metadata=part['intelligence'];counts.update(metadata['counts'])
 if start%2500==0:print('Analysed',min(start+500,len(data['papers'])),flush=True)
data['intelligence']={**metadata,'counts':dict(counts)}
news=read(ROOT/'data/news.json',{'items':[],'feeds':[]}); starters=read(ROOT/'data/news-seed.json',{'items':[]}); news['items']=sorted({x['url']:x for x in starters['items']+news['items']}.values(),key=lambda x:x.get('date',''),reverse=True); news['items']=[x for x in news['items'] if news_relevant(x)];data['news']=news
print('Serialising catalogue',flush=True)
template=(ROOT/'src/index.html').read_text(encoding='utf-8');css=(ROOT/'src/style.css').read_text(encoding='utf-8');js=(ROOT/'src/app.js').read_text(encoding='utf-8')
for extra in ['intelligence.js','discovery-map.js','evidence-pages.js']:
 js=js.replace('function render(){',(ROOT/'src'/extra).read_text(encoding='utf-8')+'\nfunction render(){',1)
raw=json.dumps(data,ensure_ascii=False,separators=(',',':'))
payload=raw.replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
html=template.replace('/*__STYLE__*/',css).replace('/*__DATA__*/',payload).replace('/*__SCRIPT__*/',js)
(out/'index.html').write_text(html,encoding='utf-8');(out/'.nojekyll').touch();(out/'catalog.json').write_text(raw,encoding='utf-8')
print(f'Built {len(data["papers"])} papers, {len(data["edges"])} edges',flush=True)
