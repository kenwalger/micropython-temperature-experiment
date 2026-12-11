import argparse, ast
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(); p.add_argument('output',type=Path); a=p.parse_args()
    chunks=[]
    paths=[ROOT/'firmware/journal'/ (n+'.py') for n in ('layout','codec','descriptor','record','storage','recovery','fram')]+[ROOT/'tools/fram_recovery_probe.py']
    for path in paths:
        source=path.read_text(encoding='utf8'); lines=source.splitlines(keepends=True)
        for node in ast.parse(source).body:
            if isinstance(node,ast.ImportFrom) and (node.level or (node.module or '').startswith('firmware.')):
                for i in range(node.lineno-1,node.end_lineno): lines[i]='\n'
        chunks.append(''.join(lines))
    source='\n'.join(chunks)+'\nif __name__ == "__main__":\n    device_main()\n'
    compile(source,'bundle','exec'); a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('x',encoding='utf8') as f: f.write(source)
    print('RECOVERY BUNDLE CREATED',a.output)
if __name__=='__main__': main()
