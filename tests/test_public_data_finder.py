import sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'skills/public-data-finder/scripts'))
import run_public_data_finder as p

class Counts(unittest.TestCase):
    def search(self, **counts):
        args=p.build_parser().parse_args(['search','--query','장학금','--limit','1','--service-key','TEST'])
        reply={'data':[{'목록명':'가'},{'목록명':'나'}],'currentCount':2,**counts}
        with patch.object(p,'discover_latest_endpoint',return_value=p.Endpoint('/x','목록','20260101','oas')),patch.object(p,'request_json',return_value=reply):
            return p.search(args)
    def test_match_count_is_not_the_whole_catalog(self):
        r=self.search(matchCount=53,totalCount=103410);text=p.as_text(r)
        self.assertEqual((r['match_count'],r['total_count']),(53,103410))
        self.assertIn('53건 중 1건 표시',text);self.assertNotIn('103410',text.replace(',',''))
    def test_missing_match_count_is_not_replaced_by_total(self):
        self.assertIn('건수 확인 안 됨',p.as_text(self.search(totalCount=103410)))
