"""완성된 HWPX를 제출용 HWP로 바꾸고 정해진 파일명으로 저장한다.

파일명: YYMMDD_국내출장 정산 신청서(성명).hwp / YYMMDD_연수여비 정산 신청서(성명).hwp
날짜는 spec의 date 첫 날짜(여러 날이면 시작일)를 쓴다.
"""
import argparse
import json
import re
import subprocess
import zipfile
from pathlib import Path

import olefile

HERE = Path(__file__).resolve().parent
TITLES = {'domestic': '국내출장 정산 신청서', 'training': '연수여비 정산 신청서'}


def final_name(spec):
    m = re.match(r'\s*(\d{4})\D+(\d{1,2})\D+(\d{1,2})', spec['date'])
    if not m:
        raise ValueError('date에서 날짜를 읽지 못함: ' + spec['date'])
    y, mo, d = m.groups()
    return f"{y[2:]}{int(mo):02d}{int(d):02d}_{TITLES[spec['kind']]}({spec['traveler']}).hwp"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--spec', required=True)
    ap.add_argument('--hwpx', required=True, help='fill_trip_hwpx.py로 만든 HWPX')
    ap.add_argument('--out-dir', help='기본: HWPX와 같은 폴더')
    a = ap.parse_args()
    spec = json.loads(Path(a.spec).read_text(encoding='utf-8'))
    src = Path(a.hwpx).resolve()
    out = Path(a.out_dir or src.parent).resolve() / final_name(spec)
    if out.exists():
        raise FileExistsError(out)
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                        str(HERE / 'hwpx_to_hwp.ps1'), str(src), str(out)],
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    status = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr.strip()
    if 'save=True' not in status or not out.exists():
        raise RuntimeError('HWP 변환 실패: ' + status)
    with zipfile.ZipFile(src) as z:
        n_img = sum(1 for n in z.namelist() if n.startswith('BinData/'))
    with olefile.OleFileIO(str(out)) as o:
        n_bin = sum(1 for e in o.listdir() if e[0] == 'BinData')
    if n_bin < n_img:
        raise RuntimeError(f'HWP 그림 수 부족: HWPX {n_img}개 → HWP {n_bin}개')
    print(json.dumps({'output': str(out), 'hancom': status, 'images_hwpx': n_img, 'images_hwp': n_bin},
                     ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
