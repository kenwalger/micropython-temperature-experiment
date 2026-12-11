"""Build temporary probe from local source; no device access."""
import argparse
import ast
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    chunks = []
    for name in ('layout', 'storage', 'fram'):
        source = (ROOT/'firmware'/'journal'/(name+'.py')).read_text(encoding='utf8')
        lines = source.splitlines(keepends=True)
        for node in ast.parse(source).body:
            if isinstance(node, ast.ImportFrom) and node.level:
                for i in range(node.lineno-1,node.end_lineno):
                    lines[i] = '\n'
        chunks.append(''.join(lines))
    chunks.append((ROOT/'firmware/experiments/fram_adapter_probe.py').read_text(encoding='utf8'))
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open('x',encoding='utf8') as f:
        f.write('\n'.join(chunks))
    print('Created',args.output)
if __name__ == '__main__':
    main()
