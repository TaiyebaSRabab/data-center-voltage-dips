"""Fast consistency checks on the supplied results. Run with python verify_results.py."""
import csv
import json
from itertools import product
from pathlib import Path
import numpy as np

DATA = Path(__file__).resolve().parent / 'data'

def read(name):
    return np.loadtxt(DATA / (name+'.csv'),delimiter=',',skiprows=1)

def main():
    s = json.loads((DATA/'summary.json').read_text())
    grid=read('schedule_search')
    assert len(np.unique(grid[:,:5],axis=0))==9108
    feasible=(grid[:,5]>=4.65)&(grid[:,6]<=1.15+1e-12)
    assert np.array_equal(feasible,grid[:,7])
    assert grid[feasible & (grid[:,4]==0),0].min()==4400
    assert grid[feasible,0].min()==500
    assert abs(s['nominal'][2]-4.663697)<1e-6
    assert 57 < s['cable_crossover_mOhm'] < 59
    for name,spacing,banks in [('phase_audit',180,[800,900,1000]),('spacing_190',190,[800])]:
        a=read(name)
        expected={(c,p,0,spacing+x,2*spacing+y,3*spacing+z)
                  for c,p,x,y,z in product(banks,range(5),*([range(-10,11,5)]*3))}
        assert len(a)==len(expected) and set(map(tuple,a[:,:6]))==expected
        np.testing.assert_allclose(a[:,7],(a[:,5]+550)/1000)
        assert np.array_equal(a[:,8],(a[:,6]>=4.65)&(a[:,7]<=1.15+1e-12))
        for cap in banks:
            rows=a[a[:,0]==cap]
            print(f'{spacing} us / {cap} uF: {int(rows[:,8].sum())}/625 pass, {rows[:,6].min():.6f} V minimum, {rows[:,7].max():.3f} ms maximum')
    a=read('phase_audit')
    fine=read('refinement')
    assert len(fine)==6
    for r in fine:
        b=a[a[:,0]==r[0]]
        np.testing.assert_array_equal(r[:6],b[b[:,6].argmin(),:6])
        assert abs(r[7]-b[:,6].min())<.0002
    with (DATA/'spice_verification.csv').open() as f:
        sp={r['deck']:float(r['rail_min_v']) for r in csv.DictReader(f)}
    assert len(sp)==9
    assert (read('boundary')[:,1]<4.65).all() and sp['timing_boundary']<4.65
    assert np.sum(read('spacing_190')[:,8])==624
    assert np.sum(read('phase_audit')[:,8])==1875
    for k,v in s['details'].items():
        assert abs(v['vmin']-sp[k+'_averaged'])<.001
    for k,label in [('production_12V','nominal'),('worst_corner','derated')]:
        assert abs(s['verification'][label]['switching_min_V']-sp[k+'_switching'])<.003
    print('All consistency checks passed.')
if __name__=='__main__':
    main()
