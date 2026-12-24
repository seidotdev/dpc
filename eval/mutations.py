"""Negative controls for the generation, key and capacity invariants."""
import os
from pathlib import Path
import subprocess
import tempfile

root=Path(__file__).resolve().parents[1]
source=(root/'formal/Assembly.lean').read_text()
with tempfile.TemporaryDirectory() as folder:
    target=Path(folder)/'Mutation.lean'
    for name,guard,replacement,needle in [
        ('epoch','s.up = true ∧ t.generation = s.generation ∧ t.revision','s.up = true ∧ True ∧ t.revision','t.generation = s.generation : Prop'),
        ('authorization','(allowed : s.write = true)','(allowed : True)','auth'),
        ('capacity','d + load s.ledger ≤ cap','True','space'),
        ('identity','k ∉ s.ledger.map Prod.fst','True','fresh')]:
        assert source.count(guard)==1
        target.write_text(source.replace(guard,replacement))
        trial=subprocess.run([os.getenv('LEAN','lean'),target],capture_output=True,text=True)
        assert trial.returncode!=0 and 'error:' in trial.stdout and needle in trial.stdout,trial.stdout
        print(name, 'proof rejected',next(l.split('error:')[1] for l in trial.stdout.splitlines() if 'error:' in l))
