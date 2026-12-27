"""Reproduce the simulated 5 V rail study. Requires NumPy."""
from pathlib import Path
from itertools import product
import csv
import json
import numpy as np

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data'
DATA.mkdir(exist_ok=True)
VREF, LIMIT, DEADLINE = 5., 4.65, 1.15e-3
START, RISE, HOLD = 0.75e-3, 10e-6, 0.53e-3
FINISH = HOLD + 2*RISE
FREQ, L, CIN, RCABLE = 200e3, 3e-6, 1.2e-3, .016
RDCR, BASE, JOB = .003, 4., 8.
TAU, GAIN, KI, CURRENT_GAIN = 16e-6, 62., 260000., .22
EDGE_TIME = 25e-9
CAPS = np.arange(300, 6801, 100)
DELAYS = np.arange(0, 201, 10)
JITTER = 10
GUARD = .010

def esr(cap_uf):
    return .002 + 5. / np.asarray(cap_uf)

def duty(vin, vo_f, il_f, iz, rsw):
    cmd = np.clip(BASE + GAIN*(VREF - vo_f) + iz, 0., 52.)
    return np.clip((VREF + (RDCR+rsw)*il_f + CURRENT_GAIN*(cmd-il_f))/vin, .01, .95)

def solve(cap, starts, bus=12., *, pwm=False, cap_factor=1., esr_factor=1.,
          dt=.5e-6, trace=False, cable_resistance=RCABLE, carrier_offset_us=0.):
    """Integrate the averaged converter or resolve both PWM switch states.
    PWM steps must divide a period and align with the carrier offset.
    PWM uses a continuous comparator and resolves partial duty at a switching edge.
    All waveforms start with a 0.75 ms settling interval.
    """
    starts = START + np.asarray(starts, dtype=float).reshape(-1,4)*1e-6
    n = len(starts)
    c = np.broadcast_to(np.asarray(cap, dtype=float), (n,))
    ceff = c*1e-6*cap_factor
    resr = esr(c)*esr_factor
    rsw = .004 if bus == 12. else .010
    period = 1/FREQ
    length = int(round(2.65e-3/dt))
    full_trace = []
    ymin = np.full(n, np.inf)
    tmin = np.zeros(n)
    energies = np.zeros((6,n))
    stored_at_release = np.zeros(n)
    x = np.array([np.full(n,u) for u in (bus,VREF,BASE,VREF,BASE,0.)])

    def load(t):
        rel = t-starts
        return BASE+JOB*np.minimum(np.clip(rel/RISE,0.,1.),
                            np.clip((FINISH-rel)/RISE,0.,1.)).sum(axis=1)

    def detail(z, demand, phase):
        vin, vc, il, vo_f, il_f, iz = z
        vo = vc + resr*(il-demand)
        d = duty(vin, vo_f, il_f, iz, rsw)
        edge_i = .5*EDGE_TIME*FREQ*np.maximum(il_f,0.)
        cable_i = (bus-vin)/cable_resistance
        if pwm:
            g = np.clip(.5+(d-phase)/(dt*FREQ),0.,1.) 
        else:
            g = d
        return vo, d, edge_i, cable_i, g

    def deriv(z, demand, phase):
        vin, vc, il, vo_f, il_f, iz = z
        vo, d, edge_i, cable_i, g = detail(z,demand,phase)
        return np.array([(cable_i-g*il-edge_i)/CIN, (il-demand)/ceff,
                         (g*vin-vo-(RDCR+rsw)*il)/L,
                         (vo-vo_f)/TAU, (il-il_f)/TAU, KI*(VREF-vo_f)])

    for k in range(length+1):
        t = k*dt
        demand = load(t)
        vin, vc, il, vo_f, il_f, iz = x
        vo, d, edge_i, cable_i, g = detail(x,demand,(t*FREQ)%1.)
        if abs(t-START)<dt/10:
            stored_at_release = .5*(CIN*vin**2+ceff*vc**2+L*il**2)
        if t >= START-1e-12:
            update = vo < ymin
            ymin = np.minimum(ymin,vo)
            tmin = np.where(update,t,tmin)
            if k < length:
                energies += dt*np.array([cable_resistance*cable_i**2, (RDCR+rsw)*il**2,
                    vin*edge_i, resr*(il-demand)**2, vo*demand, bus*cable_i])
        if trace:
            full_trace.append([t,vo[0],demand[0],il[0],d[0],vin[0],cable_i[0]])
        if k < length:
            midt = t+dt/2
            # Use one midpoint carrier evaluation for both stages so switching
            # volt-seconds are not double-counted at discontinuities.
            carrier = (midt/period + np.asarray(carrier_offset_us)*1e-6*FREQ)%1.
            xm = x+dt/2*deriv(x,demand,carrier)
            x += dt*deriv(xm,load(midt),carrier)
    completion = starts.max(axis=1)-START+FINISH
    stored_end = .5*(CIN*vin**2+ceff*vc**2+L*il**2)
    residual = energies[-1]-energies[:-1].sum(axis=0)-(stored_end-stored_at_release)
    result = dict(vmin=ymin,tmin=tmin,finish=completion,energy=energies,residual=residual)
    if trace:
        result['trace'] = np.asarray(full_trace)
    return result

def write(name, header, rows):
    with (DATA/name).open('w',newline='') as f:
        out=csv.writer(f)
        out.writerow(header)
        out.writerows(rows)

def schedule_grid():
    # Jobs are interchangeable. Search monotonic absolute offsets with at least
    # 20 us between launches. Three uniform rows overlap the second grid.
    return np.asarray([(0,a,b,c) for a,b,c in
                       product(range(20,201,20),repeat=3)
                       if b>=a+20 and c>=b+20]+
                      [(0,d,2*d,3*d) for d in DELAYS if 3*d<=600])

def main():
    cap = np.repeat(CAPS,len(DELAYS))
    delays = np.tile(DELAYS,len(CAPS))
    uniform = delays[:,None]*np.arange(4)[None,:]
    grid = solve(cap,uniform)
    write('uniform_sweep.csv',['cap_uF','spacing_us','min_V','min_time_ms_from_release',
        'completion_ms','meets_constraints'],
        [(c,d,v,1e3*(t-START),1e3*f,int(v>=LIMIT and f<=DEADLINE+1e-12))
         for c,d,v,t,f in zip(cap,delays,grid['vmin'],grid['tmin'],grid['finish'])])
    baseidx = np.flatnonzero((delays==0)&(grid['vmin']>=LIMIT))[0]
    simultaneous = int(cap[baseidx])
    schedule = schedule_grid()
    # Evaluate the full 20 us nonuniform grid at every bank value.
    nc = len(schedule)
    nominal_cap = np.repeat(CAPS,nc)
    nominal_jobs = np.tile(schedule,(len(CAPS),1))
    nom = solve(nominal_cap,nominal_jobs)
    ok = ((nom['vmin']>=LIMIT)&(nom['finish']<=DEADLINE+1e-12))
    viable = np.flatnonzero(ok)
    k = min(viable,key=lambda i:(nominal_cap[i],nom['finish'][i],-nom['vmin'][i]))
    nominal = (int(nominal_cap[k]),nominal_jobs[k].tolist(),float(nom['vmin'][k]))
    write('schedule_search.csv',['cap_uF','start1_us','start2_us','start3_us','start4_us',
        'min_V','completion_ms','meets_constraints'],
        [(c,*o,v,f*1e3,int(g)) for c,o,v,f,g in
         zip(nominal_cap,nominal_jobs,nom['vmin'],nom['finish'],ok)])

    # Robust policy: first job anchors release, remaining jobs may be early
    # or late. Test every corner plus the nominal timing for each candidate.
    jitter = np.asarray([(0,*j) for j in product((-JITTER,JITTER),repeat=3)]
                        +[(0,0,0,0)])
    candidates = schedule[(schedule[:,1]>=20) & (schedule[:,-1]+JITTER<=600)]
    offs = (candidates[:,None,:]+jitter[None,:,:]).reshape(-1,4)
    # Pre-screen in full tolerance conditions. Sweep caps in increasing order.
    robustness=[]
    robust = None
    for c in CAPS:
        rr = solve(c,offs,cap_factor=.8,esr_factor=1.35)
        variants = rr['vmin'].reshape(len(candidates),len(jitter))
        worst = variants.min(axis=1)
        done = rr['finish'].reshape(variants.shape).max(axis=1)
        for o,v,f in zip(candidates,worst,done):
            robustness.append((c,*o,v,f*1e3,int(v>=LIMIT+GUARD and f<=DEADLINE+1e-12)))
        passing = np.flatnonzero((worst>=LIMIT+GUARD)&(done<=DEADLINE+1e-12))
        if len(passing):
            b = min(passing,key=lambda i:(done[i],-worst[i]))
            w = int(variants[b].argmin())
            robust = (int(c), candidates[b].tolist(), float(worst[b]),
                      offs.reshape(len(candidates),len(jitter),4)[b,w].tolist())
            break
    write('tolerance_search.csv',['nominal_cap_uF','start1_us','start2_us','start3_us',
        'start4_us','worst_corner_min_V','worst_completion_ms','meets_guarded_constraints'],robustness)
    assert robust is not None
    # Spot-check 125 interior/edge timings at a 5 us lattice for the selected bank.
    sensitivity = np.asarray(robust[1]) + np.asarray([(0,*j) for j in product(range(-10,11,5),repeat=3)])
    ar = solve(robust[0],sensitivity,cap_factor=.8,esr_factor=1.35)
    assert float(ar['vmin'].min()) >= LIMIT
    write('jitter_sensitivity.csv',['start1_us','start2_us','start3_us','start4_us','min_V','completion_ms'],
          [(*o,v,f*1e3) for o,v,f in zip(sensitivity,ar['vmin'],ar['finish'])])
    details = {}
    names = [('simultaneous_small',nominal[0],[0]*4,12.,1.,1.),
             ('staggered_small',nominal[0],nominal[1],12.,1.,1.),
             ('simultaneous_minimum',simultaneous,[0]*4,12.,1.,1.),
             ('production_12V',robust[0],robust[1],12.,1.,1.),
             ('production_48V',robust[0],robust[1],48.,1.,1.),
             ('worst_corner',robust[0],robust[3],12.,.8,1.35)]
    for tag,c,o,b,df,ef in names:
        r=solve(c,o,b,cap_factor=df,esr_factor=ef,trace=True)
        details[tag]=dict(cap_uF=c, offsets_us=o,bus_V=b,
                          vmin=float(r['vmin'][0]), finish_ms=float(1e3*r['finish'][0]),
                          min_time_us=float(1e6*(r['tmin'][0]-START)),
                          energy_mJ=(1e3*r['energy'][:,0]).tolist(),
                          energy_balance_residual_mJ=float(1e3*r['residual'][0]))
        write(tag+'.csv',['time_s','rail_V','load_A','inductor_A','duty','local_bus_V',
                         'cable_A'],r['trace'][::2])
    # Ideal-switch cross-check at 80 and 160 points per carrier period.
    comparison={}
    for label,c,o,cfac,efac in [('nominal',robust[0],robust[1],1.,1.),
                                 ('derated',robust[0],robust[3],.8,1.35)]:
        avg = solve(c,o,cap_factor=cfac,esr_factor=efac,dt=.25e-6,trace=True)
        loose = solve(c,o,pwm=True,cap_factor=cfac,esr_factor=efac,dt=62.5e-9)
        fine = solve(c,o,pwm=True,cap_factor=cfac,esr_factor=efac,dt=31.25e-9,trace=True)
        raw=fine['trace']
        bins=raw[:-1].reshape(-1,160,7)
        periods=bins.mean(axis=1)
        avg_grid=np.interp(periods[:,0],avg['trace'][:,0],avg['trace'][:,1])
        keep=periods[:,0]>=START
        rms=float(np.sqrt(np.mean((avg_grid[keep]-periods[keep,1])**2)))
        comparison[label]=dict(average_min_V=float(avg['vmin'][0]),
            switching_min_V=float(fine['vmin'][0]),
            switching_coarse_min_V=float(loose['vmin'][0]),cycle_avg_rmse_V=rms)
        write('pwm_'+label+'.csv',['time_s','pwm_cycle_average_V','averaged_model_V',
            'pwm_cycle_min_V','pwm_cycle_max_V'],
            zip(periods[:,0],periods[:,1],avg_grid,bins[:,:,1].min(axis=1),bins[:,:,1].max(axis=1)))
    out=dict(voltage_limit=LIMIT,deadline_ms=DEADLINE*1e3,guard_V=GUARD,interior_jitter_min_V=float(ar['vmin'].min()),simultaneous_cap_uF=simultaneous,
             nominal=nominal,robust=robust,details=details,verification=comparison)
    (DATA/'summary.json').write_text(json.dumps(out,indent=2))
    print(json.dumps(out,indent=2))

if __name__=='__main__':
    main()
