import sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'skills/g2b-bid-search/scripts'))
import run_g2b_bid_search as g

class Pages(unittest.TestCase):
    def query(self, pages, *opts):
        args=g.build_parser().parse_args(['search','--query','AI','--scope','all','--per-page','1','--service-key','TEST',*opts]); replies=[{'response':{'header':{'resultCode':'00'},'body':{'totalCount':3,'items':[{'bidNtceNo':str(i),'bidNtceNm':title}]}}} for i,title in pages]
        with patch.object(g,'request_json',side_effect=replies): return g.search(args)
    def test_later_matches_and_limit(self):
        r=self.query([(1,'other'),(2,'AI one'),(3,'AI two')],'--limit','1');self.assertEqual(len(r['results']),1);self.assertEqual(r['matched'],2);self.assertTrue(r['complete'])
    def test_partial_zero(self):
        r=self.query([(1,'other')],'--max-pages','1');self.assertFalse(r['complete']);self.assertIn('일부 조회',g.as_text(r))
    def test_repeated_page(self):
        r=self.query([(1,'other'),(1,'other')]);self.assertFalse(r['complete'])
    def test_period_is_split_into_seven_days(self):
        w=g.split_windows(g.parse_day('2026-12-01'),g.parse_day('2026-12-15'))
        self.assertEqual(w,[('202612090000','202612152359'),('202612020000','202612082359'),('202612010000','202612012359')])
    def test_default_is_one_window(self):
        a=g.build_parser().parse_args(['search']);self.assertEqual(len(g.split_windows(*g.resolve_period(a))),1)
    def test_error_response_is_readable(self):
        args=g.build_parser().parse_args(['search','--service-key','TEST']);bad={'nkoneps.com.response.ResponseError':{'header':{'resultCode':'07','resultMsg':'입력범위값 초과 에러'}}}
        with patch.object(g,'request_json',return_value=bad),self.assertRaisesRegex(g.G2BError,'07.*입력범위값'): g.search(args)
    def test_budget_exhausted_leaves_old_window_incomplete(self):
        args=g.build_parser().parse_args(['search','--service-key','TEST','--days','14','--max-pages','1']);ok={'response':{'header':{'resultCode':'00'},'body':{'totalCount':0,'items':[]}}}
        with patch.object(g,'request_json',return_value=ok) as m: r=g.search(args)
        self.assertEqual(m.call_count,1);self.assertFalse(r['complete'])
    def test_all_scope_matches_organization(self):
        reply={'response':{'header':{'resultCode':'00'},'body':{'totalCount':1,'items':[{'bidNtceNo':'1','bidNtceNm':'용역','dminsttNm':'가상기관'}]}}}
        args=g.build_parser().parse_args(['search','--query','가상기관','--scope','all','--service-key','TEST'])
        with patch.object(g,'request_json',return_value=reply) as m: r=g.search(args)
        self.assertEqual(r['matched'],1);self.assertNotIn('PPSSrch',m.call_args[0][0])
