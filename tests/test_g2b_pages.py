import sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'skills/g2b-bid-search/scripts'))
import run_g2b_bid_search as g

class Pages(unittest.TestCase):
    def query(self, pages, *opts):
        args=g.build_parser().parse_args(['search','--query','AI','--per-page','1','--service-key','TEST',*opts]); replies=[{'response':{'header':{'resultCode':'00'},'body':{'totalCount':3,'items':[{'bidNtceNo':str(i),'bidNtceNm':title}]}}} for i,title in pages]
        with patch.object(g,'request_json',side_effect=replies): return g.search(args)
    def test_later_matches_and_limit(self):
        r=self.query([(1,'other'),(2,'AI one'),(3,'AI two')],'--limit','1');self.assertEqual(len(r['results']),1);self.assertEqual(r['matched'],2);self.assertTrue(r['complete'])
    def test_partial_zero(self):
        r=self.query([(1,'other')],'--max-pages','1');self.assertFalse(r['complete']);self.assertIn('일부 조회',g.as_text(r))
    def test_repeated_page(self):
        r=self.query([(1,'other'),(1,'other')]);self.assertFalse(r['complete'])
