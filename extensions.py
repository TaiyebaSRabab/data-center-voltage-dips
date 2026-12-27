"""Evaluate all selected jitter corners in PWM and sweep cable resistance."""
from itertools import product
from pathlib import Path
import json
import numpy as np
from simulate import DATA, FINISH, DEADLINE, LIMIT, solve, write

def main():
    result = json.loads((DATA/'summary.json').read_text())
    cap, schedule, _, _ = result['robust']
    offsets = np.asarray(schedule) + np.asarray(
        [(0,*j) for j in product((-10,10),repeat=3)]+[(0,0,0,0)])
    tests = solve(cap,offsets,pwm=True,cap_factor=.8,esr_factor=1.35,dt=31.25e-9)
    write('pwm_jitter_corners.csv',['start1_us','start2_us','start3_us','start4_us','min_V','completion_ms'],
          [(*o,v,f*1e3) for o,v,f in zip(offsets,tests['vmin'],tests['finish'])])
    k = int(tests['vmin'].argmin())
    result['pwm_corner_audit'] = dict(min_V=float(tests['vmin'][k]), offsets_us=offsets[k].tolist(),
                                     max_completion_ms=float(tests['finish'].max()*1000))
    result['pwm_corner_audit']['passes'] = bool(tests['vmin'][k]>=LIMIT and
                                               tests['finish'].max()<=DEADLINE)
    resistance=np.arange(8.,101.,4.)
    curve=[]
    for r in resistance:
        a,b=(solve(cap,schedule,bus,cable_resistance=r*1e-3) for bus in (12.,48.))
        ea,eb=(x['energy'][:,0]*1e3 for x in (a,b))
        curve.append([r,ea[0],eb[0],ea[:4].sum(),eb[:4].sum(),a['vmin'][0],b['vmin'][0]])
    write('cable_crossover.csv',['cable_mOhm','cable_12V_mJ','cable_48V_mJ',
        'loss_12V_mJ','loss_48V_mJ','min_12V','min_48V'],curve)
    a=np.asarray(curve)
    diff=a[:,3]-a[:,4]
    assert (diff[0]<0<diff[-1])
    result['cable_crossover_mOhm']=float(np.interp(0,diff,resistance))
    (DATA/'summary.json').write_text(json.dumps(result,indent=2))
    print(result['pwm_corner_audit'],result['cable_crossover_mOhm'])

if __name__=='__main__':
    main()
