"""Fetch exactly the three pinned upstream assay tables for a scratch rerun."""
from pathlib import Path
import hashlib,json,urllib.request
R=Path(__file__).resolve().parents[1];receipt=json.load(open(R/'SOURCE_DATA.json'));target=R/'sources/upstream/data';target.mkdir(parents=True,exist_ok=True)
for item in receipt['files']:
 path=target/item['path']
 if path.exists():assert hashlib.sha256(path.read_bytes()).hexdigest()==item['sha256'];continue
 data=urllib.request.urlopen('https://raw.githubusercontent.com/regev-lab/splicing-interpretable-distillation/'+receipt['upstream_commit']+'/data/'+item['path'],timeout=90).read();assert hashlib.sha256(data).hexdigest()==item['sha256'];path.write_bytes(data);print('Fetched',item['path'])
(R/'sources/data-acquisition.json').write_text(json.dumps(receipt,indent=2)+'\n')
