"""Generate LTspice-compatible SPICE decks from the simulation cases."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CIR = ROOT/'circuits'
CIR.mkdir(exist_ok=True)

def deck(label, bus, cap, offsets, switching, cf=1, ef=1):
    r_switch = .004 if bus==12 else .010
    stage = (
        """* Complementary ideal switches with finite on resistance
Bramp ramp 0 V={time*FS-floor(time*FS)}
Bhigh high 0 V={V(duty)>V(ramp)}
Blow low 0 V={1-V(high)}
Supper vin sw high 0 gate
Slower sw 0 low 0 gate
.model gate SW(Ron={RS} Roff=1e8 Vt=0.5 Vh=0)
Rpath sw lp {RD}
""" if switching else
        """* Power-balanced averaged switch model
Bswitch sw 0 V={V(duty)*V(vin)}
Bdraw vin 0 I={V(duty)*I(Vsense)}
Rpath sw lp {RD+RS}
"""
    )
    parts = f"""{label} | simulated 5 V rail
* 12 V and 48 V feeds use the same output rail and synthetic four-job load.
* Set COUT, ESR, and offsets below to explore other cases.
.param BUS={bus:g} COUT={cap*1e-6*cf:.12g} ESR={(.002+5./cap)*ef:.12g} RS={r_switch:g}
.param FS=200k RD=3m KINT=260k
Vsource src 0 {{BUS}}
Rcable src vin 16m
Cin vin 0 1200u IC={{BUS}}
Bedge vin 0 I={{0.5*25n*FS*max(V(ifilt),0)}}
{stage}Lphase lp li 3u IC=4
Vsense li out 0
Resr out vc {{ESR}}
Cout vc 0 {{COUT}} IC=5
Ibase out 0 4
"""
    for index, offset in enumerate(offsets, 1):
        parts += f'Ijob{index} out 0 PULSE(0 8 {750+offset:g}u 10u 10u 530u 10m)\n'
    parts += """* Controller: filtered Vout and inductor current, outer PI, inner P.
Bisense is 0 V={I(Vsense)}
Rif is ifilt 16
Cif ifilt 0 1u IC=4
* Ideal buffer prevents the measurement filter from loading the output.
Bmirror vm 0 V={V(out)}
Rvb vm vv 16
Cvb vv 0 1u IC=5
Bint 0 integ I={KINT*(5-V(vv))}
Cint integ 0 1 IC=0
Bcmd icmd 0 V={min(52,max(0,4+62*(5-V(vv))+V(integ)))}
Bduty duty 0 V={min(0.95,max(0.01,(5+(RD+RS)*V(ifilt)+0.22*(V(icmd)-V(ifilt)))/max(V(vin),1)))}
* Loss telemetry as voltage-valued power probes (1 V per W).
Bpcable p_cable 0 V={(V(src)-V(vin))*(V(src)-V(vin))/0.016}
Bppath p_cond 0 V={(RD+RS)*I(Vsense)*I(Vsense)}
Bpedge p_edge 0 V={V(vin)*0.5*25n*FS*max(V(ifilt),0)}
Bpesr p_esr 0 V={(V(out)-V(vc))*(V(out)-V(vc))/ESR}
"""
    timestep = "25n" if switching else "250n"
    parts += f""".tran {timestep} 2.65m 0 {timestep} UIC
.meas tran rail_min_V MIN V(out) FROM=750u TO=2.65m
.meas tran cable_energy_J INTEG V(p_cable) FROM=750u TO=2.65m
.meas tran conduction_energy_J INTEG V(p_cond) FROM=750u TO=2.65m
.meas tran switching_proxy_energy_J INTEG V(p_edge) FROM=750u TO=2.65m
.meas tran output_esr_energy_J INTEG V(p_esr) FROM=750u TO=2.65m
.save V(out) V(vin) V(sw) V(duty) I(Vsense) V(p_cable) V(p_cond) V(p_edge) V(p_esr)
.end
"""
    return parts

def main():
    study=json.loads((ROOT/'data'/'summary.json').read_text())
    for name,result in study['details'].items():
        worst = name=='worst_corner'
        args = (result['bus_V'], result['cap_uF'], result['offsets_us'])
        (CIR/(name+'_averaged.cir')).write_text(deck(name,*args,False,.8 if worst else 1,1.35 if worst else 1))
        if name in ('production_12V','worst_corner'):
            (CIR/(name+'_switching.cir')).write_text(deck(name,*args,True,.8 if worst else 1,1.35 if worst else 1))

if __name__=='__main__':
    main()
