"""Placement of the single Framework card board, no wiring. OVERWRITES ../framework_card.kicad_pcb.

Outline, screw holes, cage position and height limits are those of the two boards of leia's SFP-Framwork-13, joined
at the laptop's side wall: 26 mm wide in the slot, 27.4 mm outside, for a 30 mm wide case.
F = top (cage side, faces the lids), B = underside (faces the tub). x 0..30 across, y 0 the laptop's side face, +y to the plug."""
import sys,re
from board_tools import *
OUT=ROOT+'/framework_card.kicad_pcb'
E=1.5;yf=-44.6;ys=28.0           # plug where Framework's own card has it
NL,NR=6.3,23.7                   # neck through the wall between the case screws
OUTL=[(1.3+E,yf),(28.7-E,yf),(28.7,yf+E),(28.7,-5.9-E),(28.7-E,-5.9),(NR,-5.9),(NR,1.6),(28-E,1.6),(28,1.6+E),(28,26.9-E),(28-E,26.9),(23.9,26.9),(23.9,30.4-E),(23.9-E,30.4),(20,30.4),(20,ys),
 (18.05,ys),(18.05,ys+.96),(11.95,ys+.96),(11.95,ys),(10,ys),(10,30.4),(6.1+E,30.4),(6.1,30.4-E),(6.1,26.9),(2+E,26.9),(2,26.9-E),(2,1.6+E),(2+E,1.6),(NL,1.6),(NL,-5.9),(1.3+E,-5.9),(1.3,-5.9-E),(1.3,yf+E)]
s=Layout(ROOT+'/layout/framework_card.net',{'usbc_sfp':ROOT+'/lib/usbc_sfp.pretty'},OUTL,.8,6)
P=s.parts;s.nocourt=('J501','J502','H701','H702')
SCREWS=[(3.6,-42.2),(26.4,-42.2),(3.6,-8.3),(26.4,-8.3),(4.1,14.5),(25.9,8.5),(25.9,23.8)]   # M2
s.put('H701',*SCREWS[0],0,'F');s.put('H702',*SCREWS[3],0,'F')
for i,(x,y) in enumerate(SCREWS):
    if i not in (0,3):s.hole('H%d'%(i+1),x,y,2.2)
    s.keepout('F',x-2.4,y-2.4,x+2.4,y+2.4,why='screw head')
s.keepout('F',15-8.125,yf-1,15+8.125,-1,why='cage')
s.keepout('F',0,-1,30,40,1.4,'card lid')
for x0,y0,x1,y1 in ((1,yf-1,2.45,-5.5),(27.55,yf-1,29,-5.5),(1,yf-1,6.2,-39.6),(23.8,yf-1,29,-39.6),(1,-10.9,6.2,-5.5),(23.8,-10.9,29,-5.5),
                    (1,7.9,3.25,22.1),(26.75,6.1,29,27.2),(1,11.9,6.6,17.1),(23.8,6.1,29,11),(24,21.3,29,27.2),(13,-44.7,24,-43.3)):s.keepout('B',x0,y0,x1,y1,why='tub support')
s.keepout('B',0,-50,30,-1.3,2.7,'tub floor outside, 1 mm thick')
s.keepout('B',0,-1.3,30,40,1.75,'tub floor in the slot')
s.keepout('B',0,26.9,30,31,1.4,'plug end floor')
s.keepout('FB',10.6,ys-2.3,19.4,30,why='USB-C plug')
s.put('J401',15,ys,0,'F');s.put('J501',15,-3,90,'F');s.put('J502',15,-3,90,'F')
for q in P['J502'].fp.Pads():
    a=q.GetPosition();x,y=a.x/1e6,-a.y/1e6
    for n,u,v in s.geo(P['J502'],'F',90)[0]:s.keepout('B',15+u-1.05,-3+v-1.05,15+u+1.05,-3+v+1.05,why='cage leg')
    break
for x in (10.2,19.8):s.keepout('B',x-1.05,-10.25,x+1.05,-8.15,why='connector peg')
# FPGA on the underside in the slot, balls A1..A14 towards the SFP+ connector: SFP+ goes straight down, USB 3 round the
# left side to the plug, so that no two fast pairs cross
s.half={'U1':4.35};UX,UY=15.,13.;s.put('U1',UX,UY,0,'B')
if s.padpos('U1','A1')[0][1]>UY:s.put('U1',UX,UY,180,'B')
print('A1',s.padpos('U1','A1'),'A14',s.padpos('U1','A14'))
def fixed(r,x,y,pin,test):
    for rot in (0,90,180,270):
        s.put(r,x,y,rot,'B');a,b=s.padpos(r,pin)[0]
        if test(a-x,b-y):return
    raise SystemExit(r)
up=lambda a,b:b>.3;down=lambda a,b:b<-.3
for r,x in (('C307',12.0),('C305',12.9),('C306',16.75),('C308',17.65)):fixed(r,x,-2.6,next(k for k,v in P[r].net.items() if 'C_' not in v[-6:]),up)
for r,x in (('C301',8.6),('C302',9.5)):fixed(r,x,19.5,next(k for k,v in P[r].net.items() if 'TXC' in v),up)
for rot in (90,270):
    s.put('U402',12.6,24.2,rot,'B')
    if s.padpos('U402','1')[0][0]<12:break
print('U402',[(n,round(s.padpos('U402',n)[0][0],2),P['U402'].net[n]) for n in '12345'])
for box in ((7.6,6.4,10.6,23.2),(7.6,6.4,13.2,8.7),(13.6,.6,15.5,8.7),(11.4,-4.4,15.4,1.8),(15.9,-4.4,18.4,8.7),(10.6,20.5,15.2,26)):s.keepout('B',*box,why='fast lines')
near=lambda r,*t:s.target.setdefault(r,[]).extend(t)
ball=lambda n:[k for k,v in P['U1'].net.items() if v.split('/')[-1]==n]
ck=[('U1',ball(n)[0]) for n in ('REFCLK0_P','REFCLK0_N')]
for r,w in (('R309',3.),('C313',2.),('C314',2.),('Y301',2.)):near(r,(None,ck,w));s.side[r]='B'
near('Y303',(None,[(UX,UY)],1.));near('U401',(None,[('J401','A6')],1.));near('U602',(None,[('U601','56')],.3))
HS=re.compile(r'(USB_SS_|SFP_TD|SFP_RD|REFCLK0_[PNO])')
def weight(net,ref):
    n=net.split('/')[-1]
    if net=='GND' or 'unconnected' in net:return 0
    if 'LANE3' in n:return .1 if ref.startswith('TP') else 1.
    if ref.startswith('TP'):return .05
    if n.startswith('SW_'):return 4
    if HS.match(n):return 2.5
    if 'FB' in n:return 2
    if n.startswith(('XIN','XOUT','XTAL','RP_X')):return 2
    if n=='VBUS_C':return 1.5
    if n.startswith('QSPI'):return .8
    if n.startswith('USB_'):return .6
    if n in ('3V3','VBUS_SW','1V8','3V3_AON','VBUS'):return .12 if ref[0]=='C' else .25
    if re.match(r'(0V9|1V2|1V8|3V3)',n):return .5
    return .25
s.weight=weight;s.defside='BF';s.sidepen=.3;s.gap=.13
g=[('U1',k) for k in ball('GND')]
for r,p in P.items():
    if r[0]=='C' and r[1]=='1' and p.net.get('2')=='GND' and int(r[1:])>=124 and '0402' in p.fpn:
        b=ball(p.net['1'].split('/')[-1])
        if b:near(r,('1',[('U1',k) for k in b],3.),('2',g,.4));s.side[r]='FB'     # also straight behind the FPGA
for r in P:
    if r[0]=='L' and r[1:].isdigit():s.side[r]='F'         # 3 mm high coils beside the cage
# status LEDs on top under light holes in the lid, at least 4 mm apart so that they can be told apart
for r,x,y in (('D704',24.4,-23.1),('D703',26.9,-26.25),('D702',24.4,-29.4),('D701',26.9,-32.55)):s.put(r,x,y,0,'F')
for r in ('J601','J602'):s.side[r]='F'                      # programming contacts, reachable with the lids off
pins=[k for k,n in P['U601'].net.items() if n.split('/')[-1] in ('3V3_AON','RP_1V1')]
caps=[r for r in P if r[:2]=='C6' and P[r].net.get('2')=='GND']
for r in caps:
    n=P[r].net['1'];c=[k for k in pins if P['U601'].net[k]==n]
    if c:same=[q for q in caps if P[q].net['1']==n];near(r,('1',[('U601',c[same.index(r)%len(c)])],2.))
area=lambda r:(lambda b:(b[2]-b[0])*(b[3]-b[1]))(s.geo(P[r],'F',0)[1])
free=[r for r in P if not P[r].fixed];tp=[r for r in free if r.startswith('TP')]
first='R309 C313 C314 Y301 U401 D401 FB401 L103 U105 L101 U103 L102 U104 L501 L502 U601 U602 U201 J601 J602 Y601'.split()
bga=[r for r in free if r in s.target and r[0]=='C' and r not in first]
rest=sorted((r for r in free if r not in tp+first+bga),key=area,reverse=True)
if __name__=='__main__':
    if '\n\t(segment' in open(OUT).read() and '--erase-wiring' not in sys.argv:raise SystemExit('The board is wired. This script would erase the wiring; add --erase-wiring if you want that.')
    s.auto(first+bga+rest,passes=6);s.auto(tp,passes=1);s.save(OUT)
    for r in first+['Y303','U402']:print(r,P[r].pos and [round(v,1) if type(v)==float else v for v in P[r].pos])
