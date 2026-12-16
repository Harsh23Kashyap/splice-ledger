"""Build a Pages artifact from an explicit runtime inventory."""
from pathlib import Path
import hashlib,json,shutil
R=Path(__file__).resolve().parents[1];source=R/'site';out=R/'_site'
files=['index.html','app.mjs','style.css','data.json','data.sha256']+[p.name for p in sorted(source.glob('*-index.json'))]+['blocks/'+p.name for p in sorted((source/'blocks').glob('*.json'))]
if out.exists():shutil.rmtree(out)
out.mkdir()
for name in files:
 target=out/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source/name,target)
manifest={n:hashlib.sha256((out/n).read_bytes()).hexdigest() for n in files};(out/'publication-manifest.json').write_text(json.dumps({'files':manifest,'scope':'Runtime only; source article PDFs, private contacts, drafts, QA and raw multimodel CSVs excluded.'},indent=2)+'\n');print(len(files)+1,'runtime files')
