"""Rebuild all summaries and the offline pilot in a new folder outside this repository."""
import argparse
from pathlib import Path
import sys
import subprocess
import zipfile
import csv
import math

ROOT = Path(__file__).resolve().parent
REVISION = 'd510cc472f80efa867def667f6b3d806085cc94d'


def check_values(a, b):
    if a == b:
        return True
    try:
        return math.isclose(float(a), float(b), rel_tol=1e-7, abs_tol=1e-7)
    except ValueError:
        return False


def verify(out):
    for old in sorted([*ROOT.glob('order_*.csv'), *ROOT.glob('profile_*.csv')]):
        with old.open(encoding='utf-8-sig', newline='') as f, (out/old.name).open(
                encoding='utf-8-sig', newline='') as g:
            for line,(x,y) in enumerate(zip(csv.reader(f),csv.reader(g),strict=True),1):
                if len(x)!=len(y) or not all(check_values(a,b) for a,b in zip(x,y)):
                    raise ValueError(f'{old.name}, row {line} differs')
        print('Verified',old.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, required=True)
    parser.add_argument('--work', type=Path, required=True, help='New directory outside this project')
    args = parser.parse_args()
    work = args.work.resolve()
    archive = args.archive.resolve(strict=True)
    if ROOT == work or ROOT in work.parents or work.exists():
        parser.error('Choose a new work directory outside this repository')
    with zipfile.ZipFile(archive) as z:
        if z.comment.decode() != REVISION:
            parser.error(f'Expected archive {REVISION}')
    work.mkdir(parents=True)
    results = work / 'results'
    results.mkdir()
    def launch(script, *argv):
        subprocess.run([sys.executable, ROOT/script, *argv], cwd=work, check=True)
    launch('extract.py', archive)
    launch('analyze.py')
    launch('profile.py', '--out', results)
    launch('run_order.py','--input',work/'trials.csv.gz','--out',results)
    launch('build.py','--source',work,'--archive',archive,'--out',work/'viewer')
    verify(results)
    print('Private working files:', work)


if __name__ == '__main__':
    main()
