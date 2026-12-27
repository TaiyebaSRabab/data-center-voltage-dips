"""Repeat each bank's limiting timing case at successively finer resolution."""
import numpy as np
from simulate import DATA,solve,write

def main():
    a=np.loadtxt(DATA/'phase_audit.csv',delimiter=',',skiprows=1)
    worst=np.stack([b[b[:,6].argmin()] for b in (a[a[:,0]==c] for c in np.unique(a[:,0]))])
    rows=[]
    for step in [15.625,7.8125]:
        sim=solve(worst[:,0],worst[:,2:6],pwm=True,cap_factor=.8,esr_factor=1.35,
                  carrier_offset_us=worst[:,1],dt=step*1e-9)
        for r,v in zip(worst,sim['vmin']):
            rows.append([*r[:6],step,v])
        print(step,sim['vmin'],flush=True)
    write('refinement.csv',['rated_uF','phase_us','job1_us','job2_us','job3_us','job4_us','step_ns','min_V'],rows)
if __name__=='__main__':
    main()
