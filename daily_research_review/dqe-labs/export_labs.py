"""Build native models through the installed Classiq SDK, without synthesis."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import shutil
from importlib.metadata import version
from course import get,here
from sdk import export

def make(u):
    u.lab.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory() as d:
        export(u.rows,u.fix,Path(d))
        for name in ('starter.qmod','solution.qmod'):
            shutil.copyfile(Path(d)/name,u.lab/name)
    for name in ('sdk.py','check.py'):
        shutil.copyfile(here/name,u.lab/name)
    shutil.copyfile(u.model,u.lab/'model.py')

if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('lessons',nargs='*',type=int)
    print('SDK',version('classiq'))
    for i in args.parse_args().lessons or range(1,24):
        make(get(i))
        print(f'{i:02}',flush=True)
