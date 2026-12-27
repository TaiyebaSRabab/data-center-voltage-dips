"""Build the recruiter-ready vector PDF from the study CSV files."""
from pathlib import Path
import json
import sys

import numpy as np
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor, white
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle

ROOT=Path(__file__).resolve().parent
DATA=ROOT/'data'
RESULTS=json.loads((DATA/'summary.json').read_text())
D=RESULTS['details']
NAVY=HexColor('#10283B')
DARK=HexColor('#193649')
INK=HexColor('#1C3449')
MUTE=HexColor('#476274')
LIGHT=HexColor('#DFE9ED')
FAINT=HexColor('#F1F4FA')
VIOLET=HexColor('#5D4993')
ORANGE=HexColor('#A24924')
BLUE=HexColor('#3156A0')
PALE=HexColor('#D5E4FA')
W,H=612,792
out=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'Voltage_Droop_Study.pdf'
c=canvas.Canvas(str(out),pagesize=(W,H),pageCompression=1)
c.setTitle('Scheduling against voltage droop')
c.setAuthor('Taiyeba S. Rabab')

def tx(x,y,s,size=10,color=INK,font='Helvetica'):
    c.setFillColor(color)
    c.setFont(font,size)
    c.drawString(x,y,str(s))

def para(x,top,s,width=522,size=10.3,leading=15,color=MUTE):
    p=Paragraph(s,ParagraphStyle('body',fontName='Helvetica',
        fontSize=size,leading=leading,textColor=color))
    _,h=p.wrap(width,700)
    p.drawOn(c,x,top-h)
    return top-h

def line(x1,y1,x2,y2,color=LIGHT,width=1):
    c.setStrokeColor(color);c.setLineWidth(width);c.line(x1,y1,x2,y2)

def box(x,y,w,h,color=FAINT):
    c.setFillColor(color);c.rect(x,y,w,h,stroke=0,fill=1)

def page(num,title,sub):
    tx(44,751,'TAIYEBA S. RABAB  /  POWER ELECTRONICS PORTFOLIO',9,VIOLET,'Helvetica-Bold')
    tx(44,712,title,26,NAVY,'Helvetica-Bold')
    para(44,692,sub,525)
    footer(num)

def footer(num,dark=False):
    color=PALE if dark else MUTE
    line(44,42,568,42, DARK if dark else LIGHT)
    tx(44,25,'DATA-CENTER POINT-OF-LOAD STUDY   /   ALL RESULTS SIMULATED',8,color,'Helvetica-Bold')
    tx(552,25,f'{num:02}',8,color,'Helvetica-Bold')

def table(top,heads,rows,widths):
    x=44
    box(x,top-23,sum(widths),23,DARK)
    for head,w in zip(heads,widths):
        tx(x+8,top-15,head,8.2,white,'Helvetica-Bold');x+=w
    y=top-23
    for i,row in enumerate(rows):
        if i%2==0: box(44,y-24,sum(widths),24,FAINT)
        x=44
        for cell,w in zip(row,widths):
            tx(x+8,y-16,cell,8.7,INK,'Helvetica-Bold' if x==44 else 'Helvetica')
            x+=w
        line(44,y-24,44+sum(widths),y-24)
        y-=24
    return y

def read(name):
    return np.loadtxt(DATA/(name+'.csv'),delimiter=',',skiprows=1,ndmin=2)

def chart(x,y,w,h,xr,yr,xt,yt,xlab,ylab,series,refs=()):
    L,R,B,T=x+46,x+w-11,y+32,y+h-19
    def xp(a):return L+(a-xr[0])/(xr[1]-xr[0])*(R-L)
    def yp(a):return B+(a-yr[0])/(yr[1]-yr[0])*(T-B)
    for a in yt:
        Y=yp(a);line(L,Y,R,Y)
        c.setFont('Helvetica',8);c.setFillColor(MUTE);c.drawRightString(L-6,Y-3,f'{a:g}')
    for a in xt:
        X=xp(a);line(X,B,X,T)
        c.setFont('Helvetica',8);c.setFillColor(MUTE);c.drawCentredString(X,B-13,f'{a:g}')
    line(L,B,R,B,MUTE);line(L,B,L,T,MUTE)
    tx(L,T+6,ylab,8,MUTE,'Helvetica-Bold')
    tx(L,B-26,xlab,8,MUTE)
    c.saveState()
    clip=c.beginPath();clip.rect(L,B,R-L,T-B);c.clipPath(clip,stroke=0,fill=0)
    for a in refs:
        c.setDash(4,3);line(L,yp(a),R,yp(a),MUTE,.85);c.setDash()
    for xs,ys,col in series:
        p=c.beginPath()
        for i,(a,b) in enumerate(zip(xs,ys)):
            (p.lineTo if i else p.moveTo)(xp(a),yp(b))
        c.setStrokeColor(col);c.setLineWidth(1.55);c.drawPath(p)
    c.restoreState()

def legend(x,y,items):
    for name,col in items:
        line(x,y+3,x+17,y+3,col,2)
        tx(x+23,y,name,8,MUTE)
        x+=36+c.stringWidth(name,'Helvetica',8)

audit=read('phase_audit')
fine=read('refinement')
banks=[800,900,1000]
series={cap:audit[audit[:,0]==cap] for cap in banks}
margin=lambda a:1000*(a[:,6].min()-RESULTS['voltage_limit'])
def section(n,title):
    c.bookmarkPage(str(n));c.addOutlineEntry(title,str(n))
section(1,'Design decision')
tx(44,751,'TAIYEBA S. RABAB    /    ELECTRICAL ENGINEERING',9,VIOLET,'Helvetica-Bold')
line(44,736,568,736,BLUE,1.3)
tx(43,683,'Scheduling against voltage droop',32,NAVY,'Helvetica-Bold')
para(44,656,'Can four compute jobs share a smaller capacitor bank if they start a fraction of a millisecond apart?',510,15,20,INK)
box(44,490,524,104,NAVY)
tx(60,535,'88.6%',35,white,'Helvetica-Bold')
tx(60,511,'LESS CAPACITANCE',9,PALE,'Helvetica-Bold')
para(215,571,'In the averaged model, 170 µs between starts cut the smallest passing bank from <b>4,400 to 500 µF</b>. The batch took 510 µs longer and finished 90 µs before the deadline.',332,11.5,16,white)
tx(44,459,'How much margin is enough?',16,NAVY,'Helvetica-Bold')
para(44,441,'The simulated 5 V rail must stay at or above 4.65 V. The last job must finish within 1.150 ms. The four pulses draw the same added charge in every schedule. The search minimizes rated capacitance over a finite grid.',522,11,15)
rows=[]
for cap in banks:
    a=series[cap]
    rows.append((f'{cap:,} µF',f'{a[:,6].min():.5f} V',f'{margin(a):.2f} mV',f'{a[:,7].max():.3f} ms',f'{int(a[:,8].sum())} / {len(a)}'))
table(376,['Rated bank','Lowest rail','Margin','Latest finish','Cases passed'],rows,[105,106,96,103,114])
para(44,267,'Switching simulations at 180 µs spacing, with reduced capacitance, raised series resistance, launch jitter and five switching phases. These cases use different assumptions from the nominal comparison above.',521,9.5,13)
tx(44,213,'Design choice for a follow-up prototype',15,INK,'Helvetica-Bold')
para(44,196,f'I would test <b>900 µF</b> first. The extra 100 µF buys {margin(series[900])-margin(series[800]):.1f} mV of worst-case margin at the same completion time. At the finest step, the limiting 800 µF case left just 1.10 mV. Neither option has been tested on hardware.',519,11.3,16,INK)
box(44,66,524,58,FAINT)
para(56,111,'<b>Open question.</b> The tests limit undervoltage and completion time only. A real design also needs an upper voltage limit. The simultaneous 500 µF case reaches 6.51 V after the load falls.',498,10,14,INK)
footer(1);c.showPage()
section(2,'Launch timing')
# 2. Scheduling tradeoff and trace overlay.
page(2,'Same charge, different timing','Design targets of 4.65 V minimum and 1.150 ms maximum completion, measured from the first job release.')
tx(44,648,'Voltage dip versus launch spacing',14,INK,'Helvetica-Bold')
u=read('uniform_sweep')
curves=[]
for cap,col in [(500,ORANGE),(800,VIOLET),(4400,BLUE)]:
    a=u[u[:,0]==cap]
    curves.append((a[:,1],1000*(5-a[:,2]),col))
chart(42,401,526,223,(0,200),(150,1000),[0,40,80,120,160,200],
      [200,350,500,650,800,950],'Spacing between consecutive jobs (µs)','Dip below 5 V (mV)',curves,[350])
legend(89,626,[('500 µF',ORANGE),('800 µF',VIOLET),('4,400 µF',BLUE),('350 mV limit',MUTE)])
tx(44,375,'Output rail and load current at 500 µF',14,INK,'Helvetica-Bold')
s=read('simultaneous_small');t=read('staggered_small')
x1=1e3*(s[:,0]-.00075);x2=1e3*(t[:,0]-.00075)
legend(89,352,[('Simultaneous',ORANGE),('170 µs spacing',VIOLET)])
xspec=(-.08,1.35)
chart(42,205,526,137,xspec,(4,6.65),[0,.3,.6,.9,1.2],[4,4.65,5,5.5,6,6.5],
      'Time from first release (ms)','Load rail (V)',
      [(x1,s[:,1],ORANGE),(x2,t[:,1],VIOLET)],[4.65])
chart(42,76,526,119,xspec,(0,40),[0,.3,.6,.9,1.2],[0,12,24,36],
      'Time from first release (ms)','Aggregate load (A)',
      [(x1,s[:,2],ORANGE),(x2,t[:,2],VIOLET)])
para(88,66,'Each job adds 4.32 mC. The simultaneous 500 µF case also overshoots to 6.51 V after release.',470,8.3,11)
c.showPage()

# 3. Validation and distribution energy tradeoff.
section(3,'Switching phase and jitter')
page(3,'What a single clock phase misses','A 200 kHz switching cycle lasts 5 µs. The first nine switching tests always started jobs at the same phase. Advancing the carrier by 0 to 4 µs reveals the sensitivity to that assumption.')
tx(44,631,'Worst margin above 4.65 V at each carrier offset',14,INK,'Helvetica-Bold')
curves=[]
for cap,col in zip(banks,[ORANGE,BLUE,VIOLET]):
    a=series[cap]
    curves.append((range(5),[margin(a[a[:,1]==p]) for p in range(5)],col))
legend(88,605,[('800 µF',ORANGE),('900 µF',BLUE),('1,000 µF',VIOLET)])
chart(42,392,526,207,(0,4),(-4,55),list(range(5)),[0,10,20,30,40,50],'Carrier advance at release (µs)','Minimum voltage margin (mV)',curves,[0])
tx(44,367,'The limiting case for each capacitor bank',14,INK,'Helvetica-Bold')
rows=[]
for cap in banks:
    a=series[cap];r=a[a[:,6].argmin()]
    b=fine[fine[:,0]==cap]
    rows.append((f'{cap:,} µF',f'{r[1]:g} µs',', '.join(str(int(z)) for z in r[2:6]),*[f'{v:.5f}' for v in [r[6],*b[:,7]]]))
table(352,['Bank','Offset','Job starts (µs)','31.25 ns','15.625 ns','7.8125 ns'],rows,[75,63,153,77,77,79])
para(44,240,'The last three columns show the minimum rail voltage in volts as the integration step is halved. Only the limiting case at each bank was rerun at finer steps. Lines connect samples only.',522,9.8,14)
tx(44,185,'Why more delay can hurt',14,INK,'Helvetica-Bold')
para(44,166,'Fix the first start at zero. Shift each remaining start independently by -10, -5, 0, 5 or 10 µs from 180, 360 and 540 µs. At each of five carrier offsets, run all 125 combinations with 80% of rated capacitance and 135% of nominal equivalent series resistance (ESR).',521,10.5,15)
para(44,111,'An extra 625 cases at 190 µs spacing exposed one failure at 800 µF. With 4 µs carrier advance and starts at 0, 200, 370 and 575 µs, Python gave 4.64965 V at 7.8125 ns and ngspice gave 4.64844 V. Both miss 4.65 V. The counts describe a test grid, not failure probabilities.',521,10.5,15,INK)
c.showPage()
section(4,'Model comparison and distribution losses')
page(4,'Model agreement and energy losses','800 µF at zero carrier offset. Derated launches occur at 0, 190, 350 and 530 µs.')
tx(44,650,'Averaged versus switching model',14,INK,'Helvetica-Bold')
v=RESULTS['verification']; spice=RESULTS.get('spice_verification',{})
if not spice:
    import csv
    with (DATA/'spice_verification.csv').open() as f:
        saved={r['deck']:float(r['rail_min_v']) for r in csv.DictReader(f)}
    spice={k:{'switching_min_V':saved[n+'_switching']} for k,n in [('nominal','production_12V'),('derated','worst_corner')]}
rows=[]
for key,label in [('nominal','800 µF nominal'),('derated','800 µF derated')]:
    row=v[key]
    sp=spice.get(key,{}).get('switching_min_V')
    rows.append((label,f"{row['average_min_V']:.4f}",f"{row['switching_min_V']:.4f}",
                 f"{1000*row['cycle_avg_rmse_V']:.2f}",f'{sp:.4f}' if sp is not None else '—'))
table(633,['Case','Average min (V)','PWM min (V)','Cycle RMSE (mV)','ngspice PWM (V)'],
    rows,[128,96,94,103,103])
w=read('pwm_derated')
tm=1e3*(w[:,0]-.00075)
chart(42,376,526,161,(.27,.54),(4.62,5.01),[.28,.34,.4,.46,.52],
      [4.65,4.72,4.79,4.86,4.93,5.00],'Time from release (ms)','Derated load rail (V)',
      [(tm,w[:,3],HexColor('#8AABBD')),(tm,w[:,4],HexColor('#8AABBD')),
       (tm,w[:,1],VIOLET),(tm,w[:,2],ORANGE)],[4.65])
legend(89,549,[('PWM min/max band',HexColor('#8AABBD')),('PWM cycle mean',VIOLET),('Averaged',ORANGE)])
tx(44,352,'12 V versus 48 V at the same 5 V load',14,INK,'Helvetica-Bold')
rows=[]
for tag in ['production_12V','production_48V']:
    e=D[tag]['energy_mJ']
    rows.append((f"{D[tag]['bus_V']:.0f} V feed",*(f'{i:.3f}' for i in [e[0], e[1]+e[2],e[3],sum(e[:4]),e[4]])))
table(334,['Feed','Cable (mJ)','Buck (mJ)','Cap ESR (mJ)','Total loss (mJ)','Load (mJ)'],
      rows,[85,80,85,85,94,95])
b=read('cable_crossover')
chart(42,78,526,158,(8,100),(4,20),[8,20,40,60,80,100],[4,8,12,16,20],
      'Round-trip cable resistance (mΩ)','Total modeled losses (mJ)',
      [(b[:,0],b[:,3],ORANGE),(b[:,0],b[:,4],VIOLET)])
legend(89,249,[('12 V',ORANGE),('48 V',VIOLET)])
para(88,64,'Over 1.90 ms at 16 mΩ, 48 V saves 93% in cable loss but raises total loss. Crossover occurs near 57.7 mΩ.',475,8.3,11)
c.showPage()

# 4. Circuit, inputs, and reproduction.
section(5,'Circuit and reproduction')
page(5,'Circuit and reproduction','Run the supplied .cir decks for the simultaneous, staggered, 12 V, 48 V, and tolerance cases.')
tx(44,649,'Synchronous buck power stage',14,INK,'Helvetica-Bold')
def nt(x,y,w,h,label,detail):
    box(x,y,w,h,FAINT)
    tx(x+8,y+h-16,label,9,VIOLET,'Helvetica-Bold')
    tx(x+8,y+8,detail,8.4,MUTE)
def arrow(x1,y,x2):
    line(x1,y,x2,y,MUTE,1)
    line(x2-4,y+3,x2,y,MUTE,1)
    line(x2-4,y-3,x2,y,MUTE,1)
y=574
nt(44,y,89,43,'DC feed','12 V or 48 V')
nt(149,y,99,43,'Cable + input cap','16 mΩ, 1,200 µF')
nt(264,y,87,43,'Switch pair','200 kHz PWM')
nt(367,y,97,43,'Output filter','3 µH, Cout + ESR')
nt(480,y,88,43,'5 V load rail','4 A idle + jobs')
for a,b_ in [(133,149),(248,264),(351,367),(464,480)]:
    arrow(a,y+21,b_)
nt(181,506,222,42,'Voltage PI + proportional current loop','Filtered Vout and inductor current feed duty control')
line(525,574,525,526,MUTE);line(525,526,403,526,MUTE)
line(181,526,160,526,MUTE);line(160,526,160,557,MUTE)
line(160,557,307,557,MUTE);line(307,557,307,574,MUTE)
tx(44,498,'Model assumptions',14,INK,'Helvetica-Bold')
yy=para(44,484,'<b>Workload.</b> Each job ramps up over 10 µs, holds 8 A for 530 µs, and ramps down over 10 µs. Starts vary by schedule. The four incremental pulses always demand 17.28 mC in total. There is 0.750 ms of settling before release.')
yy=para(44,yy-8,'<b>Converter.</b> Inductor DCR is 3 mΩ. The assumed effective switch on-resistance is 4 mΩ at 12 V and 10 mΩ at 48 V. Switching-transition energy is a first-order estimate with a 25 ns combined edge time. Bank ESR is 2 mΩ + 5 Ω·µF / C in µF. The tolerance search multiplies capacitance by 0.80 and ESR by 1.35.')
yy=para(44,yy-8,'<b>Search.</b> Rated capacitance uses 100 µF steps from 300 to 6,800 µF. The search includes uniform starts in 10 µs increments and nonuniform starts on a 20 µs lattice through 200 µs. The guarded search tests eight timing corners and nominal timing against a 10 mV averaged reserve. Page 3 expands the timing checks.')
yy=para(44,yy-8,'<b>Scope.</b> Switched cases resolve the upper and lower PWM intervals. Device-specific switching transients, input impedance interactions from other loads, thermal effects, and hardware measurements are outside the model.')
tx(44,yy-27,'Reproduce the study',14,INK,'Helvetica-Bold')
yy=para(44,yy-39,'Open a supplied <b>.cir</b> deck in LTspice, run the transient, and plot <b>V(out)</b>. The README explains how to regenerate the sweep tables, waveforms, and plots.')
# Discrete switching power path with the controller abstracted.
tx(44,204,'Switching deck power path',11.5,INK,'Helvetica-Bold')
def wire(x1,y1,x2,y2):
    line(x1,y1,x2,y2,INK,0.85)
def dot(x,y):
    c.setFillColor(INK)
    c.circle(x,y,2,stroke=0,fill=1)
def cap(x,top,bottom):
    middle=(top+bottom)/2
    wire(x,top,x,middle+3)
    wire(x-9,middle+3,x+9,middle+3)
    wire(x-9,middle-3,x+9,middle-3)
    wire(x,middle-3,x,bottom)
def resistor(x,y,width):
    for i in range(9):
        a=0 if i==0 else (4 if i%2 else -4)
        b=0 if i==8 else (4 if (i+1)%2 else -4)
        wire(x+width*i/9,y+a,x+width*(i+1)/9,y+b)
def switch_vertical(x,y):
    wire(x,y-6,x+6,y+6)
    dot(x,y-6)
    dot(x,y+6)
def source(x,y,up):
    c.setStrokeColor(INK)
    c.circle(x,y,10,stroke=1,fill=0)
    direction=1 if up else -1
    wire(x,y-5*direction,x,y+5*direction)
    wire(x,y+5*direction,x-3,y+2*direction)
    wire(x,y+5*direction,x+3,y+2*direction)
y_top,y_bottom=177,101
y_switch=148
wire(65,y_top,110,y_top)
resistor(110,y_top,37)
wire(147,y_top,241,y_top)
wire(241,y_top,241,170)
switch_vertical(241,164)
wire(241,158,241,137)
switch_vertical(241,131)
wire(241,125,241,y_bottom)
wire(241,y_switch,282,y_switch)
for i in range(4):
    c.setStrokeColor(INK)
    c.arc(282+8*i,y_switch-5,290+8*i,y_switch+5,0,180)
wire(314,y_switch,334,y_switch)
resistor(334,y_switch,36)
wire(370,y_switch,534,y_switch)
wire(65,y_bottom,534,y_bottom)
wire(65,y_top,65,150)
c.setStrokeColor(INK)
c.circle(65,139,11,stroke=1,fill=0)
tx(62,141,'+',8,INK)
tx(63,132,'-',8,INK)
wire(65,128,65,y_bottom)
cap(172,y_top,y_bottom)
wire(414,y_switch,414,142)
wire(410,142,418,142)
wire(410,142,410,130)
wire(418,142,418,130)
wire(410,130,418,130)
cap(414,130,y_bottom)
wire(534,y_switch,534,135)
source(534,125,False)
wire(534,115,534,y_bottom)
for x,y in [(172,y_top),(172,y_bottom),(241,y_switch),(241,y_bottom),(414,y_switch),(414,y_bottom)]:
    dot(x,y)
tx(48,188,'12 / 48 V',9,INK)
tx(111,188,'Cable R',9,INK)
tx(178,145,'Cin',9,INK)
tx(250,161,'QH',8,INK)
tx(251,126,'QL',8,INK)
tx(284,160,'3 µH',8,INK)
tx(337,159,'DCR',8,INK)
tx(415,159,'V(out)',9,VIOLET,'Helvetica-Bold')
tx(423,119,'ESR + Cout',8,INK)
tx(479,159,'Idle + jobs',8,INK)
para(44,77,'<link href="https://www.analog.com/en/resources/design-tools-and-calculators/ltspice-simulator.html" color="#5D4993">Analog Devices LTspice download</link>  ·  Converter values and acceptance limits are study assumptions.',525,9,13)
c.showPage();c.save()
