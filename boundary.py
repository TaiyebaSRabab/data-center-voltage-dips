"""Resolve the 190 us boundary case using two finer Python steps and a SPICE deck."""
import numpy as np
from simulate import DATA,solve,write
from build_circuits import deck,CIR

def main():
    a=np.loadtxt(DATA/'spacing_190.csv',delimiter=',',skiprows=1)
    r=a[a[:,6].argmin()]
    cap,phase=r[:2]
    jobs=r[2:6]
    text=deck('timing_boundary',12,cap,jobs,True,.8,1.35)
    text=text.replace('time*FS',f'((time+{phase:g}u)*FS)')
    (CIR/'timing_boundary.cir').write_text(text)
    rows=[]
    for step in (15.625,7.8125):
        out=solve(cap,jobs,pwm=True,cap_factor=.8,esr_factor=1.35,
                  carrier_offset_us=phase,dt=step*1e-9)
        rows.append([step,out['vmin'][0]])
    write('boundary.csv',['step_ns','min_V'],rows)
if __name__=='__main__':
    main()
