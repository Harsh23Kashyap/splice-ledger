"""Validate sealed evidence in scratch space without overwriting first receipts."""
from pathlib import Path
import hashlib,json,shutil,subprocess,sys,tempfile
R=Path(__file__).resolve().parents[1]
seals=json.load(open(R/'SCIENTIFIC_SEALS.json'))['files']
def check_seals():
 for name,sha in seals.items():assert hashlib.sha256((R/name).read_bytes()).hexdigest()==sha,name
check_seals()
with tempfile.TemporaryDirectory(prefix='splice-ledger-validation-') as tmp:
 scratch=Path(tmp)/'release';shutil.copytree(R,scratch,ignore=shutil.ignore_patterns('.git','.venv','_site','qa','sources','*.log','__pycache__'))
 (scratch/'qa').mkdir()
 reports={}
 for name in ['check_preflight.py','check_results.py','check_uncertainty.py']:
  subprocess.run([sys.executable,str(scratch/'scripts'/name)],cwd=scratch,check=True)
 for name in ['cohort/preflight.json','independent-check.json','uncertainty-check.json']:
  result=json.loads((scratch/name).read_text());assert result['pass'];reports[name]=result
 # Projection must check the ORIGINAL seals, not scratch receipts just recomputed above.
 for name in ['cohort/preflight.json','independent-check.json','uncertainty-check.json']:shutil.copy2(R/name,scratch/name)
 subprocess.run([sys.executable,str(scratch/'scripts/check_projection.py')],cwd=scratch,check=True)
 reports['projection']=json.loads((scratch/'qa/projection-check.json').read_text())
check_seals();out=R/'qa';out.mkdir(exist_ok=True);(out/'saved-validation.json').write_text(json.dumps({'pass':True,'scope':'Only saved evidence checked; original receipts untouched. No fresh fitting or teacher inference.','checks':reports,'original_scientific_files_unchanged':len(seals)},indent=2)+'\n');print('SEALED SAVED VALIDATION PASS')
