#!/usr/bin/env python3
"""Bounded, resumable, public-source harvesting. No LLM or paid API required."""
import argparse, os, sys, time, urllib.request, urllib.parse, urllib.error, json, xml.etree.ElementTree as ET, datetime as dt, re
from catalog import *
CFG=read(ROOT/'data/config.json'); NS={'a':'http://www.w3.org/2005/Atom','o':'http://a9.com/-/spec/opensearch/1.1/','x':'http://arxiv.org/schemas/atom'}
UA='TheoryAtlas/2.0 (research bibliography; GitHub Actions)'; LAST={}
def get(url,params=None,headers=None):
 if params:url+='?'+urllib.parse.urlencode(params)
 domain=urllib.parse.urlparse(url).netloc; interval=4 if 'arxiv' in domain else 1.1
 for attempt in range(3):
  time.sleep(max(0,interval-(time.monotonic()-LAST.get(domain,0))));LAST[domain]=time.monotonic()
  try:
   with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':UA,**(headers or {})}),timeout=35) as f:return f.read()
  except urllib.error.HTTPError as e:
   if e.code not in (429,500,502,503,504) or attempt==2:raise RuntimeError('HTTP '+str(e.code)+' from '+domain) from None
   retry=e.headers.get('Retry-After','');wait=int(retry) if retry.isdigit() else 5*(attempt+1)
   if wait>90:raise RuntimeError('Rate limited; retry later') from None
   time.sleep(wait)
  except (OSError,TimeoutError):
   if attempt==2:raise RuntimeError('Connection failed: '+domain) from None
   time.sleep(3*(attempt+1))
def jget(url,p=None,h=None):return json.loads(get(url,p,h))
def repo_links(s):return list(dict.fromkeys(x.rstrip('.,;)') for x in re.findall(r'https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(?:/[\w./-]+)?',s)))[:8]
def classify(p):
 if 'AI & formal proofs' in p['topics']:p['type']='AI / formal reasoning'
 if re.search(r'\bLean\s*4?\b',p['abstract']+' '+p['title'],re.I):p['lean']='Mention detected';p['leanNote']='Text mentions Lean; theorem, repository and proof status require review.'
 return p
def parse_arxiv(raw):
 root=ET.fromstring(raw);total=int(root.findtext('o:totalResults','0',NS));out=[]
 for e in root.findall('a:entry',NS):
  text=lambda k:clean(e.findtext('a:'+k,'',NS));link=text('id');a=aid(link);title=text('title');abstract=text('summary');date=text('published')[:10]
  if not a or not title:continue
  d=doi(e.findtext('x:doi','',NS));ids={'arxiv':a};
  if d:ids['doi']=d
  links={'paper':'https://arxiv.org/abs/'+a,'version':link.replace('http:','https:'),'pdf':'https://arxiv.org/pdf/'+a}
  cats=[x.get('term') for x in e.findall('a:category',NS)];p=make(id='arxiv:'+a,title=title,authors=[clean(x.findtext('a:name','',NS)) for x in e.findall('a:author',NS)],year=int(date[:4]) if date[:4].isdigit() else 0,date=date,abstract=abstract,ids=ids,links=links,sources=['arXiv'],repos=repo_links(abstract+' '+text('comment')),categories=cats)
  out.append(classify(p))
 return out,total

def arxiv_page(q,start,end,page):
 expr=f'({q}) AND submittedDate:[{start:%Y%m%d}0000 TO {end:%Y%m%d}2359]'
 size=CFG['arxiv_page_size'];return parse_arxiv(get('https://export.arxiv.org/api/query',{'search_query':expr,'start':page*size,'max_results':size,'sortBy':'submittedDate','sortOrder':'ascending'}))
def parse_dblp(raw):
 hits=raw.get('result',{}).get('hits',{});out=[]
 for hit in hits.get('hit',[]):
  x=hit['info'];title=clean(re.sub('<[^>]+>','',x.get('title',''))).rstrip('.');key=x.get('key');url=x.get('url','');d=doi(x.get('doi',''));ee=x.get('ee','');ee=ee[0] if isinstance(ee,list) and ee else ee
  if not title or not key:continue
  a=aid(ee);ids={'dblp':key};
  if d:ids['doi']=d
  if a:ids['arxiv']=a
  au=x.get('authors',{}).get('author',[]);au=au if isinstance(au,list) else [au];authors=[v.get('text','') if isinstance(v,dict) else v for v in au]
  out.append(make(id='dblp:'+key,title=title,authors=authors,year=int(x['year']) if str(x.get('year','')).isdigit() else 0,venue=x.get('venue',''),ids=ids,links={'paper':ee or url,'dblp':url},sources=['DBLP']))
 return out,int(hits.get('@total',0))
def dblp_page(q,page):
 params={'q':q,'format':'json','h':CFG['literature_page_size'],'f':page*CFG['literature_page_size'],'c':0}
 url='https://dblp.org/search/publ/api'
 try:return parse_dblp(jget(url,params,{'Accept':'application/json'}))
 except (json.JSONDecodeError,UnicodeDecodeError):
  # Official XML format is a second representation, not a fabricated result.
  params['format']='xml'
  try:root=ET.fromstring(get(url,params,{'Accept':'application/xml'}))
  except (ET.ParseError,UnicodeDecodeError):raise RuntimeError('DBLP returned neither valid JSON nor XML') from None
  hits=root.find('hits');out=[]
  if hits is None:raise RuntimeError('DBLP XML missing hits')
  for hit in hits.findall('hit'):
   info=hit.find('info')
   if info is None:continue
   x={c.tag:clean(''.join(c.itertext())) for c in info if c.tag!='authors'}
   x['authors']={'author':[clean(''.join(a.itertext())) for a in info.findall('authors/author')]};out.append({'info':x})
  return parse_dblp({'result':{'hits':{'@total':hits.get('total','0'),'hit':out}}})
def oa_abstract(ix):
 if not ix:return ''
 words={i:w for w,positions in ix.items() for i in positions if isinstance(i,int) and 0<=i<20000};return ' '.join(words[i] for i in sorted(words))
def parse_openalex(x):
 wid=x.get('id','').split('/')[-1];title=clean(x.get('title'));d=doi(x.get('doi',''));loc=x.get('primary_location') or {}; all_loc=x.get('locations') or []; ar=next((a for l in [loc]+all_loc for a in [aid(l.get('landing_page_url','')) or aid(l.get('pdf_url',''))] if a),'');
 if not ar and d.startswith('10.48550/arxiv.'):ar=aid(d.split('arxiv.')[-1])
 if not wid or not title:return None
 ids={'openalex':wid.lower()};
 if d:ids['doi']=d
 if ar:ids['arxiv']=ar
 abstract=oa_abstract(x.get('abstract_inverted_index'));links={'paper':loc.get('landing_page_url') or x.get('doi') or x['id'],'openalex':x['id']};pdf=loc.get('pdf_url') or (x.get('best_oa_location') or {}).get('pdf_url');
 if pdf:links['pdf']=pdf
 authors=[(a.get('author') or {}).get('display_name','') for a in x.get('authorships',[])];refs=['openalex:'+r.split('/')[-1].lower() for r in x.get('referenced_works',[])];source=(loc.get('source') or {}).get('display_name','')
 return classify(make(id='openalex:'+wid.lower(),title=title,authors=authors,year=x.get('publication_year') or 0,date=x.get('publication_date') or '',abstract=abstract,ids=ids,links=links,venue=source,sources=['OpenAlex'],refs=refs,citationCount=x.get('cited_by_count'),repos=repo_links(abstract)))
def oa_page(q,page,since=None):
 headers={};key=os.environ.get('OPENALEX_API_KEY','');
 if key:headers['Authorization']='Bearer '+key
 fields='id,doi,title,publication_year,publication_date,primary_location,best_oa_location,locations,authorships,referenced_works,cited_by_count,abstract_inverted_index'
 params={'search':q,'per_page':CFG['literature_page_size'],'page':page+1,'select':fields}
 if since:params.update(filter='from_publication_date:'+str(since),sort='publication_date:desc')
 result=jget('https://api.openalex.org/works',params,headers)
 return [p for x in result.get('results',[]) if (p:=parse_openalex(x))],int(result.get('meta',{}).get('count',0))
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--mode',choices=['daily','backfill','literature','extensive','weekly','recover'],default='daily');ap.add_argument('--days',type=int,default=None);ap.add_argument('--query',default='');ap.add_argument('--pages',type=int,default=None);ap.add_argument('--start-year',type=int,default=2015);ap.add_argument('--budget-minutes',type=int,default=35);args=ap.parse_args();deadline=time.monotonic()+max(1,args.budget_minutes)*60;
 if args.pages is not None and not 1<=args.pages<=20:ap.error('pages must be 1..20')
 if args.days is not None and not 1<=args.days<=365:ap.error('days must be 1..365')
 if not 1991<=args.start_year<=dt.date.today().year:ap.error('start-year out of range')
 archive=read(ROOT/'data/archive.json',[]);status=read(ROOT/'data/status.json',{'runs':[]});state=status.setdefault('cursors',{});run={'at':now(),'mode':args.mode,'queries':[],'before':len(archive)};new=[];blocked=set();today=dt.datetime.now(dt.timezone.utc).date();
 def process(source,q,fn,first,pages,key,reset=False):
  entry={'source':source,'query':q,'firstPage':first,'pages':0,'records':0,'status':'ok'};run['queries'].append(entry);nextpage=first
  if source in blocked:
   entry['status']='deferred (source unavailable)';return entry
  for page in range(first,first+pages):
   if time.monotonic()>=deadline:
    entry['status']='partial (time budget)';break
   try:
    rows,total=fn(page);new.extend(rows);entry['pages']+=1;entry['records']+=len(rows);entry['reportedTotal']=total;nextpage=page+1
    if not rows or nextpage*(CFG['arxiv_page_size'] if source=='arXiv' else CFG['literature_page_size'])>=total:entry['status']='complete';nextpage=0;break
   except Exception as e:
    entry['status']='error';entry['error']=str(e)[:180] if isinstance(e,RuntimeError) else type(e).__name__
    if any(x in entry['error'].lower() for x in ('429','rate limit','neither valid','http 403','http 401','connection failed')):blocked.add(source)
    break
  if entry['status']=='ok':entry['status']='partial (page cap)'
  if key:state[key]=nextpage if not reset else 0
  print(source,q,entry['status'],entry['records'],flush=True)
  return entry
 # Resume incomplete arXiv windows from saved search reports. Split large ranges into
 # 30-day tasks; maintain pagination within each stable date range.
 if 'arxiv_recovery' not in state:
  queue=[];seen=set()
  for oldrun in status.get('runs',[]):
   for e in oldrun.get('queries',[]):
    if e.get('source')!='arXiv' or not e.get('status','').startswith('partial') or not e.get('from') or not e.get('to'):continue
    try:a=dt.date.fromisoformat(e['from']);b=dt.date.fromisoformat(e['to'])
    except ValueError:continue
    while a<=b:
     end=min(a+dt.timedelta(days=29),b);k=(e['query'],str(a),str(end))
     if k not in seen:seen.add(k);queue.append({'query':k[0],'from':k[1],'to':k[2],'page':0})
     a=end+dt.timedelta(days=1)
  state['arxiv_recovery']=queue
 if args.mode=='recover':
  queue=state['arxiv_recovery'];remaining=[]
  for task in queue:
   if time.monotonic()>=deadline or 'arXiv' in blocked:remaining.append(task);continue
   q=task['query'];a=dt.date.fromisoformat(task['from']);b=dt.date.fromisoformat(task['to']);key='recovery:'+q+':'+str(a)+':'+str(b)
   e=process('arXiv',q,lambda p:arxiv_page(q,a,b,p),task['page'],args.pages or 5,key);e.update({'from':str(a),'to':str(b)})
   if e['status']!='complete':task['page']=state.get(key,task['page']);remaining.append(task)
   state.pop(key,None)
  state['arxiv_recovery']=remaining;run['recoveryRemaining']=len(remaining)
 if args.mode in ('daily','weekly','backfill','extensive'):
  queries=[args.query] if args.query else CFG['arxiv_queries'];start=today-dt.timedelta(days=args.days or (365 if args.mode=='extensive' else CFG['recent_days']));end=today
  if args.mode=='backfill':
   # Fixed 30-day windows progress only after every configured query finishes.
   backfill_key='backfill_date'+(':'+uid('query',args.query) if args.query else '');start=dt.date.fromisoformat(state.get(backfill_key,f'{args.start_year}-01-01'));end=min(start+dt.timedelta(days=29),today)
   if start>today:queries=[]
  complete=True
  for q in queries:
   key=f'arxiv:{start}:{end}:{q}' if args.mode=='backfill' else None
   if key and state.get(key)==-1:
    continue
   e=process('arXiv',q,lambda p:arxiv_page(q,start,end,p),state.get(key,0),args.pages or (5 if args.mode=='extensive' else CFG['arxiv_pages_per_query']),key);e.update({'from':str(start),'to':str(end)});complete &= e['status']=='complete'
   if key and e['status']=='complete':state[key]=-1
   if args.mode in ('extensive','weekly') and e['status'].startswith('partial'):
    a=start;queue=state['arxiv_recovery'];existing={(t['query'],t['from'],t['to']) for t in queue}
    while a<=end:
     b=min(a+dt.timedelta(days=29),end);k=(q,str(a),str(b))
     if k not in existing:queue.append({'query':q,'from':str(a),'to':str(b),'page':0});existing.add(k)
     a=b+dt.timedelta(days=1)
  if args.mode=='backfill' and queries and complete:
   state[backfill_key]=str(end+dt.timedelta(days=1))
   for q in queries:state.pop(f'arxiv:{start}:{end}:{q}',None)
 if args.mode in ('daily','weekly','literature','extensive'):
  queries=CFG['literature_queries'];index=state.get('topic_index',0);batch=len(queries) if args.mode in ('extensive','weekly') else CFG['literature_queries_per_run'];chosen=[args.query] if args.query else [queries[(index+i)%len(queries)] for i in range(batch)];
  for q in chosen:
   for name,enabled,fn in [('DBLP',CFG['dblp_enabled'],dblp_page),('OpenAlex',CFG['openalex_enabled'],oa_page)]:
    if enabled:
     key=name+':'+q
     if args.mode=='weekly':
      since=today-dt.timedelta(days=args.days or CFG['recent_days']); year_query=q+' '+str(today.year)
      if since.year!=today.year and name=='DBLP':
       process(name,q+' '+str(since.year),lambda p:fn(q+' '+str(since.year),p),0,args.pages or 2,None)
      process(name,q,lambda p:oa_page(q,p,since) if name=='OpenAlex' else fn(year_query,p),0,args.pages or 2,None)
     else:process(name,q,lambda p:fn(q,p),state.get(key,0),args.pages or (3 if args.mode=='extensive' else 1),key)
  if not args.query and args.mode!='extensive':state['topic_index']=(index+len(chosen))%len(queries)
  # Conference-index search rotates separately, with the venue token and year.
  if args.mode in ('daily','weekly','extensive') and not args.query and CFG['dblp_enabled']:
   venues=CFG['venues'];i=state.get('venue_index',0)%len(venues);chosen_venues=venues if args.mode in ('weekly','extensive') else [venues[i]]
   for venue in chosen_venues:
    for year in ([today.year-1,today.year] if args.mode=='extensive' else sorted({today.year,(today-dt.timedelta(days=args.days or CFG['recent_days'])).year}) if args.mode=='weekly' else [today.year]):
     q=f'{venue} {year}';key='DBLP:venue:'+q if args.mode!='weekly' else None;process('DBLP',q,lambda p:dblp_page(q,p),state.get(key,0),min(args.pages or 2,3) if args.mode=='extensive' else 1,key)
   state['venue_index']=(i+1)%len(venues)
 # Expand actual bibliographic references for the most recently discovered works.
 # Only use a configured key for this extra request; do not infer technical dependence.
 if args.mode in ('daily','weekly','literature','extensive') and os.environ.get('OPENALEX_API_KEY') and CFG['openalex_enabled'] and time.monotonic()<deadline:
  known={i for p in archive+new for i in identities(p)};missing=list(dict.fromkeys(r for p in new for r in p.get('refs',[]) if r not in known and re.fullmatch(r'openalex:w[0-9]+',r)))[:35]
  if missing:
   entry={'source':'OpenAlex','query':'Referenced-work expansion','firstPage':0,'pages':0,'records':0,'status':'ok'};run['queries'].append(entry)
   try:
    fields='id,doi,title,publication_year,publication_date,primary_location,best_oa_location,locations,authorships,referenced_works,cited_by_count,abstract_inverted_index'
    result=jget('https://api.openalex.org/works',{'filter':'openalex:'+ '|'.join(r.split(':')[1].upper() for r in missing),'per_page':len(missing),'select':fields},{'Authorization':'Bearer '+os.environ['OPENALEX_API_KEY']})
    found=[p for x in result.get('results',[]) if (p:=parse_openalex(x))];new.extend(found);entry.update(pages=1,records=len(found),reportedTotal=result.get('meta',{}).get('count',0),status='complete' if len(found)==len(missing) else 'partial (unresolved references)')
   except Exception as e:entry.update(status='error',error=str(e)[:180] if isinstance(e,RuntimeError) else type(e).__name__)
 merged=combine(archive+new)
 if len(merged)>CFG['max_records']:
  run['warning']='Catalogue cap reached; older stored records preserved. Raise max_records for further ingestion.';merged=combine(archive+new)[:max(len(archive),CFG['max_records'])]
 run.update({'after':len(merged),'newRecords':max(0,len(merged)-len(archive))});status['runs']=[run]+status.get('runs',[])[:29];status['lastAttempt']=run['at'];
 if any(q['pages']>0 for q in run['queries']):status['lastSuccessfulSource']=run['at']
 write(ROOT/'data/archive.json',merged);write(ROOT/'data/status.json',status);print('Catalogue size:',len(merged))
if __name__=='__main__':main()
