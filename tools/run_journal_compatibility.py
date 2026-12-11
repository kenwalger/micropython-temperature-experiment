"""Host launcher: bundle exact local journal modules for mpremote run, no device filesystem writes."""
import argparse
import ast
from pathlib import Path

ORDER = ('layout','codec','descriptor','record','storage','recovery','journal')
ROOT = Path(__file__).resolve().parents[1]

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--output', required=True, type=Path)
    a = p.parse_args()
    chunks = ['# Generated RAM-only compatibility experiment\n']
    for name in ORDER:
        path = ROOT / 'firmware' / 'journal' / (name + '.py')
        source = path.read_text(encoding='utf-8')
        lines = source.splitlines(keepends=True)
        for node in ast.parse(source).body:
            if isinstance(node, ast.ImportFrom) and node.level:
                for i in range(node.lineno-1, node.end_lineno):
                    lines[i] = '\n'
        chunks.append('\n# Module: '+name+'\n'+''.join(lines))
    chunks.append((ROOT/'tools'/'journal_compatibility_probe.py').read_text(encoding='utf-8'))
    a.output.parent.mkdir(parents=True, exist_ok=True)
    with a.output.open('x', encoding='utf-8') as f:
        f.write('\n'.join(chunks))
    print('Created', a.output)

if __name__ == '__main__':
    main()
