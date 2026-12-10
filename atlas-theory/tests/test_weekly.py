import sys, unittest, tempfile, pathlib, json
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
import refresh
class WeeklyTests(unittest.TestCase):
 def test_weekly_full_topic_sweep(self):
  with tempfile.TemporaryDirectory() as d:
   root=pathlib.Path(d);(root/'data').mkdir(); calls=[]
   def ar(q,a,b,p):calls.append(('arxiv',q,p));return [],0
   def oa(q,p,since=None):calls.append(('oa',q,p,since));return [],0
   def db(q,p):calls.append(('dblp',q,p));return [],0
   with patch.object(refresh,'ROOT',root),patch.object(refresh,'arxiv_page',ar),patch.object(refresh,'oa_page',oa),patch.object(refresh,'dblp_page',db),patch.object(sys,'argv',['refresh','--mode','weekly']),patch.dict(refresh.os.environ,{'OPENALEX_API_KEY':''}):refresh.main()
   self.assertEqual(len([c for c in calls if c[0]=='oa']),len(refresh.CFG['literature_queries']))
   self.assertTrue(all(c[2]==0 and c[3] for c in calls if c[0]=='oa'))
   self.assertEqual(len([c for c in calls if c[0]=='arxiv']),len(refresh.CFG['arxiv_queries']))
   st=json.loads((root/'data/status.json').read_text());self.assertEqual(st['runs'][0]['mode'],'weekly')
 def test_openalex_publication_filter(self):
  with patch.object(refresh,'jget',return_value={'results':[],'meta':{'count':0}}) as get:
   refresh.oa_page('spanners',0,'2026-12-01');self.assertEqual(get.call_args.args[1]['filter'],'from_publication_date:2026-12-01')
