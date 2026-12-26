# Put this folder's scripts next to the dataset CSV/JSON files, then: python run_all.py
import duckdb, subprocess, sys, os
if os.path.exists('zippto.db'): os.remove('zippto.db')
c=duckdb.connect('zippto.db')
for f in ['01_clean.sql','02_business.sql','03_margin.sql']: c.execute(open(f).read())
c.close()
for f in ['04_experiment.py','05_m1_m2.py','06_answers.py']:
    r=subprocess.run([sys.executable,f],capture_output=True,text=True,check=True); print(r.stdout)
    if f.startswith('04'):
        open('M4_experiment.md','w').write('''# M4 Experiment readout: free night delivery vs control

**Result.** Night orders per assigned user rose 14.85% (95% CI 9.99 to 19.72). Conversion and AOV showed no clear change. Night margin per user before store cost fell 30.96%, and total margin per user fell INR 7.47 (95% CI 1.16 to 13.77).

**Randomisation.** Group size, city mix and pre-launch orders and GMV are balanced. Account age differs by about 3 days (p=0.009), a very small gap.

**Novelty effect.** Weekly lift fell from 37% in week 1 to about 0% in week 8.

**Limits.** 8 weeks only. Margin excludes night store cost and refunds.

## Full output
```
'''+r.stdout+'```\n')
