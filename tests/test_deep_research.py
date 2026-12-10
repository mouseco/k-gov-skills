import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CLI = Path(__file__).resolve().parents[1]/'skills/deep-research-pro/scripts/validate_report.py'
class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.d = Path(self.tmp.name); (self.d/'extract.txt').write_text('위원회를 둔다.', encoding='utf8')
        self.report=self.d/'report.md'; self.report.write_text('핵심 요약 [S1]\n출처\n조사 방법\n단일 출처 한계\nPDF 본문 확인 실패',encoding='utf8')
        self.src=dict(id='S1', type='hwp',locator='제6조',url='https://example.org/a',extract='extract.txt',quote='위원회를 둔다.')
        self.sources=[self.src]; self.q=[dict(question='설치 근거?',status='answered',evidence=['S1'])]
    def check(self,*args):
        p=self.d/'ledger.json';p.write_text(json.dumps(dict(sources=self.sources,questions=self.q)),encoding='utf8')
        return subprocess.run([sys.executable,str(CLI),str(self.report),*args],capture_output=True,text=True)
    def test_hwp(self): self.assertEqual(self.check().returncode,0)
    def test_pdf_failure(self): self.assertNotEqual(self.check('--require-pdf-evidence').returncode,0)
    def test_duplicate_url(self):
        self.sources.append(dict(self.src,id='S2'));self.report.write_text(self.report.read_text(encoding='utf8')+' [S2]',encoding='utf8'); self.assertNotEqual(self.check('--min-sources','2').returncode,0)
    def test_wrong_quote(self): self.src['quote']='없는 내용';self.assertNotEqual(self.check().returncode,0)
    def test_unresolved(self):
        self.q.append(dict(question='운영?',status='open',next='회의록',evidence=[])); self.assertNotEqual(self.check().returncode,0); self.assertEqual(json.loads(self.check('--gaps',str(self.d/'ledger.json')).stdout)[0]['next'],'회의록')
    def test_explore_without_decision(self):
        self.q[0]['role']='explanation'
        self.q.append(dict(question='예외는?',role='qualification',status='open',evidence=[],stop_reason='기록 비공개'))
        self.report.write_text(self.report.read_text(encoding='utf8')+'\n도입과 변화 [S1]. 기록 비공개',encoding='utf8')
        self.assertEqual(self.check('--require-analysis-depth').returncode,0)
        self.assertNotEqual(self.check('--mode','decision','--require-analysis-depth').returncode,0)
    def test_pivot(self):
        q=dict(question='다른 조건에서도?',status='open',next='독립 측정 확인',evidence=[],discovered_from=['S1'],why='측정 조건 차이')
        self.q.append(q); args=['--gaps',str(self.d/'ledger.json')]
        self.assertEqual(json.loads(self.check(*args).stdout)[0],q)
        q['discovered_from']=['S9'];self.assertNotEqual(self.check(*args).returncode,0)
