"""Materialise paper metadata from the actual catalogue; preserve reviewed source annotations.
No full-text fetching or proof checking is implied by abstract analysis.
"""
import json, hashlib, re
from collections import Counter
from catalog import ROOT, read, now, build_catalog
from intelligence import abstract_analysis, lean_classification, VERSION
SCHEMA=1

def fingerprint(p):
 fields=[VERSION,SCHEMA,p.get('title'),p.get('abstract'),p.get('ids'),p.get('links'),p.get('categories'),p.get('repos'),p.get('lean'),p.get('year'),p.get('date'),p.get('citationCount'),p.get('refs'),p.get('sources')]
 return hashlib.sha256(json.dumps(fields,ensure_ascii=False,sort_keys=True).encode()).hexdigest()

def materialise(p,review):
 a=abstract_analysis(p)
 a['formalisation']=lean_classification(p,a)
 a['reviewedClaims']=[];a['techniques']=[];a['priorWork']=[];a['openQuestions']=[]
 entry=review.get(p.get('ids',{}).get('arxiv',''),{})
 # Only attach to the abstract revision actually reviewed.
 if entry.get('abstractHash')==hashlib.sha256(p.get('abstract','').encode()).hexdigest():
  a['reviewedClaims']=entry.get('claims',[]);a['techniques']=entry.get('techniques',[]);a['priorWork']=entry.get('priorWork',[]);a['openQuestions']=entry.get('openQuestions',[])
 a['noveltyMention']=bool(re.search(r'\b(?:first (?:algorithm|deterministic|randomized|near|sublinear|polynomial)|improv(?:ed|e) (?:bound|algorithm|running time|update time)|breakthrough|optimal (?:algorithm|bound|running time)|lower bound|settle[sd]? (?:the|a) conjecture)\b',p.get('title','')+' '+p.get('abstract',''),re.I))
 a['metadataCoverage']={'abstractAvailable':bool(p.get('abstract')),'citationsKnown':p.get('citationCount') is not None,'referencesIndexed':len(p.get('refs',[])),'repositoryLinks':len(p.get('repos',[])),'sources':p.get('sources',[]),'reviewLevel':'Abstract manually reviewed' if a['reviewedClaims'] else 'Abstract heuristics' if p.get('abstract') else 'Bibliographic metadata only'}
 return a

def main():
 path=ROOT/'data/paper-metadata.json';previous=read(path,{}) or {}; old=previous.get('papers',{});review=read(ROOT/'data/reviewed-abstracts.json',{}) or {}; rh=hashlib.sha256(json.dumps(review,sort_keys=True).encode()).hexdigest();papers=build_catalog()['papers'];rows={};counts=Counter();lean=Counter();families=Counter()
 for i,p in enumerate(papers):
  fp=fingerprint(p);prior=old.get(p['id'],{});a=prior.get('analysis') if prior.get('fingerprint')==fp and previous.get('reviewHash')==rh else None
  if a is None:a=materialise(p,review)
  rows[p['id']]={'fingerprint':fp,'analysis':a};counts['papers']+=1;counts['abstracts']+=bool(p.get('abstract'));counts['formulaPapers']+=bool(a['claims']);counts['formulaGroups']+=len(a['claims']);counts['unambiguousGroups']+=sum(not c['ambiguous'] for c in a['claims']);counts['reviewedPapers']+=bool(a['reviewedClaims']);counts['reviewedVariants']+=len(a['reviewedClaims']);counts['highRelevance']+=a['score']>=6;counts['modelMentions']+=any(a['modelMentions'].values());counts['noveltyMentions']+=a['noveltyMention'];lean[a['formalisation']['kind']]+=1;families.update(a['families'])
  if (i+1)%2500==0:print('Metadata',i+1,flush=True)
 result={'schema':SCHEMA,'reviewHash':rh,'generatedAt':now(),'scope':'Uploaded catalogue; abstract-derived candidates; manually reviewed selected abstracts; no independent proof verification','counts':dict(counts),'leanCounts':dict(lean),'familyCounts':dict(families),'papers':rows}
 temp=path.with_suffix('.tmp');temp.write_text(json.dumps(result,ensure_ascii=False,separators=(',',':')),encoding='utf-8');temp.replace(path)
 print(json.dumps({k:v for k,v in result.items() if k!='papers'},indent=2),flush=True)
if __name__=='__main__':main()
