from pathlib import Path
import sys
root=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1])
source='\n\n'.join((root/p).read_text() for p in ('firmware/journal/codec.py','firmware/experiments/acquisition.py','firmware/experiments/acquisition_probe.py'))+'\nif __name__ == "__main__": device_main()\n'
compile(source,str(out),'exec')
out.parent.mkdir(parents=True,exist_ok=True)
with out.open('x',encoding='utf-8') as f: f.write(source)
print('ACQUISITION BUNDLE CREATED',out)
