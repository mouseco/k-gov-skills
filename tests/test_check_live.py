import io,json,os,sys,unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import check_live as c

class Live(unittest.TestCase):
    def one(self, fn): return c.run_check(c.Check('x','가상',fn),1,0)
    def test_retry_then_ok_and_persistent_failure(self):
        calls=[]
        def flaky(_):
            calls.append(1)
            if len(calls)==1: raise RuntimeError('잠깐 끊김')
            return '정상'
        self.assertEqual(self.one(flaky)['status'],'ok')
        def down(_): raise RuntimeError('멈춤')
        self.assertEqual(self.one(down)['status'],'fail')
    def test_missing_key_is_skipped_unless_required(self):
        def nokey(_): c.need('KGOV_TEST_MISSING')
        with patch.object(c,'CHECKS',[c.Check('x','가상',nokey)]),redirect_stdout(io.StringIO()):
            self.assertEqual(c.main([]),0);self.assertEqual(c.main(['--require-all']),1)
    def test_empty_or_wrong_answers_fail(self):
        env=dict.fromkeys(c.KEY_VARIABLES,'dummy')
        bad=[(c.g2b,{'complete':True,'matched':0,'results':[]}),(c.kosis,[]),
             (c.public_data,{'match_count':100,'total_count':100,'results':[1],'endpoint':{'source':'oas'}})]
        for fn,reply in bad:
            with self.subTest(fn.__name__),patch.dict(os.environ,env),patch.object(c,'execute',return_value=json.dumps(reply)):
                self.assertEqual(self.one(fn)['status'],'fail')
    def test_keys_are_removed_from_messages(self):
        def leak(_): raise RuntimeError('https://x?serviceKey=other&a=1 dummy-value')
        with patch.dict(os.environ,dict.fromkeys(c.KEY_VARIABLES,'dummy-value')): detail=self.one(leak)['detail']
        self.assertNotIn('dummy-value',detail);self.assertNotIn('other',detail)
    def test_timeout_and_exit_code_are_reported(self):
        with self.assertRaisesRegex(RuntimeError,'끝나지 않음'): c.execute([sys.executable,'-c','import time;time.sleep(20)'],1)
        with self.assertRaisesRegex(RuntimeError,'문제'): c.execute([sys.executable,'-X','utf8','-c','import sys;sys.exit("문제")'],20)
