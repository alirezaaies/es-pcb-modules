"""Read-only verification of the pre-review Altium snapshot."""
from pathlib import Path
import hashlib, json

root=Path(__file__).resolve().parents[1]
repo=root.parents[1]
before=json.loads((root/'sources/altium-hashes-before.json').read_text(encoding='utf-8'))
after={str(p.relative_to(repo)):hashlib.sha256(p.read_bytes()).hexdigest()
       for p in (repo/'altium').rglob('*') if p.is_file()}
missing=sorted(set(before)-set(after))
added=sorted(set(after)-set(before))
changed=sorted(k for k in before.keys() & after.keys() if before[k]!=after[k])
result={'passed':not(missing or added or changed),'files_checked':len(before),
        'missing':missing,'added':added,'changed':changed,'sha256_after':after}
(root/'sources/altium-verification.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k!='sha256_after'},indent=2))
if not result['passed']: raise SystemExit(1)
