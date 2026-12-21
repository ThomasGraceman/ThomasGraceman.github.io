import sys,unittest,pathlib,hashlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scripts'))
import metadata as m, intelligence as i
class MetadataTests(unittest.TestCase):
 def test_review_version(self):
  p={'id':'a','title':'Dynamic spanners','abstract':'Update time $O(n)$.','ids':{'arxiv':'1234.12345'},'links':{}}
  r={'1234.12345':{'abstractHash':hashlib.sha256(p['abstract'].encode()).hexdigest(),'claims':[{'kind':'Reviewed abstract'}]}}
  a=m.materialise(p,r);self.assertEqual(len(a['reviewedClaims']),1)
  p['abstract']='New version.';self.assertEqual(m.materialise(p,r)['reviewedClaims'],[])
 def test_cache_freshness(self):
  p={'id':'a','title':'Graph algorithm','abstract':'Update time $O(n)$.','ids':{},'links':{}}
  a=m.materialise(p,{});a['score']=9
  cache={'papers':{'a':{'fingerprint':m.fingerprint(p),'analysis':a}}}
  i.attach({'papers':[p]}, {},cache);self.assertEqual(p['analysis']['score'],9)
  p['abstract']='Different.';i.attach({'papers':[p]}, {},cache);self.assertNotEqual(p['analysis']['score'],9)
