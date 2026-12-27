"""Shift the 200 kHz carrier independently of the fixed job-release clock."""
from itertools import product
import numpy as np
from simulate import solve, write, LIMIT, DEADLINE

def main():
    jitters = list(product(range(-10,11,5), repeat=3))
    runs = np.array([(c,p,0,180+a,360+b,540+d)
                     for c in (800,900,1000) for p in range(5)
                     for a,b,d in jitters])
    cap, phase = runs[:,:2].T
    out = solve(cap,runs[:,2:],pwm=True,dt=31.25e-9,cap_factor=.8,
                esr_factor=1.35,carrier_offset_us=phase)
    v, t = out['vmin'],out['finish']
    ok = (v >= LIMIT) & (t <= DEADLINE+1e-12)
    write('phase_audit.csv',['rated_uF','phase_us','job1_us','job2_us','job3_us','job4_us',
          'min_V','finish_ms','passed'],[(*r,x,y*1000,int(z)) for r,x,y,z in zip(runs,v,t,ok)])
    for c in np.unique(cap):
        sel=cap==c
        k=np.flatnonzero(sel)[v[sel].argmin()]
        print(c,ok[sel].sum(),v[k],runs[k],flush=True)
if __name__=='__main__':
    main()
