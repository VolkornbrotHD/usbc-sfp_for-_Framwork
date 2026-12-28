"""Placement of the daughterboard, no wiring. OVERWRITES ../daughterboard.kicad_pcb.
Outline, screw holes, cage position, heat block and height limits are those of leia's SFP-Framwork-13 daughterboard,
unchanged. F = top (cage side, faces the outer lid), B = underside (faces the mainboard)."""
import sys,re
from board_tools import *
OUT=ROOT+'/daughterboard.kicad_pcb'
E=1.5;yf=-44.6
OUTL=[(1.3+E,yf),(28.7-E,yf),(28.7,yf+E),(28.7,-5.9-E),(28.7-E,-5.9),(23.7,-5.9),(23.7,-1.3),(6.3,-1.3),(6.3,-5.9),(1.3+E,-5.9),(1.3,-5.9-E),(1.3,yf+E)]
s=Layout(ROOT+'/layout/daughterboard.net',{'usbc_sfp':ROOT+'/lib/usbc_sfp.pretty'},OUTL,1.6,6)
P=s.parts
SCREWS=[(3.6,-42.2),(26.4,-42.2),(3.6,-8.3),(26.4,-8.3)]
s.put('H701',*SCREWS[0],0,'F');s.put('H702',*SCREWS[3],0,'F');s.nocourt=('J501','J502','H701','H702')
for i,(x,y) in enumerate(SCREWS):
    if i in (1,2):s.hole('H%d'%(i+1),x,y,2.2)
    s.keepout('F',x-2.3,y-2.3,x+2.3,y+2.3,why='screw head')
s.keepout('F',15-8.125,yf-1,15+8.125,-1,why='cage')
for x0,y0,x1,y1 in ((1,yf-1,2.45,-5.5),(27.55,yf-1,29,-5.5),(1,yf-1,6.2,-39.6),(23.8,yf-1,29,-39.6),(1,-10.9,6.2,-5.5),(23.8,-10.9,29,-5.5)):s.keepout('B',x0,y0,x1,y1,why='tub support')
s.keepout('B',10.9,-29.6,19.1,-21.4,.0,'heat block')
s.keepout('B',10.9,-21.4,19.1,-19.2,1.9,'raised strip')
s.keepout('B',8.8,-19.6,21.2,0,1.2,'mainboard tongue')
s.keepout('B',0,-50,30,0,3.1,'tub floor')
s.put('J501',15,-3,90,'F');s.put('J502',15,-3,90,'F')
for q in P['J502'].pads if False else [(15+o,-3+d) for d,o in [(-37.1,-7.125),(-37.1,1.45),(-32.1,7.125),(-27.1,-7.125),(-22.1,7.125),(-17.1,-7.125),(-17.1,-1.45),(-17.1,3.95),(-14.3,-7.125),(-14.3,7.125),(-12.1,7.125),(-9.6,-7.125),(-9.6,7.125),(-7.1,-7.125),(-4.6,-7.125),(-4.6,7.125),(-2.1,7.125),(0,-4.8),(0,0),(0,4.8)]]:
    s.keepout('B',q[0]-1,q[1]-1,q[0]+1,q[1]+1,why='cage leg')
for x in (10.2,19.8):s.keepout('B',x-1.05,-10.25,x+1.05,-8.15,why='connector peg')
s.half={'U1':4.35}
s.put('P401',15,-11.55,90,'B')
if s.padpos('P401','1')[0][1]>s.padpos('P401','59')[0][1]:s.put('P401',15,-11.55,270,'B')
UX,UY=15.,-25.5
balls=lambda n:[k for k,v in P['U1'].net.items() if v.split('/')[-1]==n]
def cost(r):
    s.put('U1',UX,UY,r,'B');d=0
    for ref,a,b in (('P401','USB_SS_A_RX_P','USB_SS_A_RX_P'),('P401','USB_SS_A_TXC_P','USB_SS_A_TX_P'),('J501','SFP_TDC_P','SFP_TD_P'),('J501','SFP_RDC_P','SFP_RD_P')):
        c=[k for k,v in P[ref].net.items() if v==a];d+=math.dist(s.padpos('U1',balls(b)[0])[0],s.padpos(ref,c[0])[0])
    return d
costs={r:round(cost(r),1) for r in (0,90,180,270)};rot=min(costs,key=costs.get);s.put('U1',UX,UY,rot,'B');print('FPGA rotation',rot,costs)
# parts of the fast lines, placed by hand so that no two pairs cross on one layer (see route_fast.py)
for r,x,y,rot in (('C308',17.55,-7.9,90),('C306',18.47,-7.9,90),('C307',11.95,-7.0,90),('C305',12.8,-7.0,90),('C301',18.2,-15.95,180),('C302',18.2,-15.05,180),
                  ('R309',12.05,-21.05,270),('C313',10.85,-20.54,0),('C314',10.85,-21.56,0),('Y301',7.1,-24.0,90)):s.put(r,x,y,rot,'B')
def flip(r,pin,test):
    if not test(*s.padpos(r,pin)[0]):x,y,rot,sd=P[r].pos;s.put(r,x,y,(rot+180)%360,sd)
flip('C308','2',lambda x,y:y<-7.9);flip('C306','2',lambda x,y:y<-7.9);flip('C307','1',lambda x,y:y<-7);flip('C305','1',lambda x,y:y<-7)
flip('C301','1',lambda x,y:x>18.2);flip('C302','1',lambda x,y:x>18.2);flip('R309','1',lambda x,y:y>-21.05);flip('C313','2',lambda x,y:x>10.85);flip('C314','2',lambda x,y:x>10.85)
for x0,y0,x1,y1 in ((13,-21.95,20.95,-21.1),(19.4,-19.1,20.95,-11.8),(20,-21.95,20.95,-19),(17,-12.8,20.9,-4.2),(16.9,-17.5,19.4,-14.5),(9.8,-22.1,12.7,-20.1),(8.7,-24.4,10.6,-20.1),(11.4,-8.3,13.2,-5.4)):
    s.keepout('B',x0,y0,x1,y1,why='fast lines')
near=lambda r,*t:s.target.setdefault(r,[]).extend(t)
ck=[('U1',balls(n)[0]) for n in ('REFCLK0_P','REFCLK0_N')]
near('Y303',(None,[(UX,UY)],1.))
HS=re.compile(r'(USB_SS_|SFP_TD|SFP_RD|REFCLK0_[PNO])')
def weight(net,ref):
    n=net.split('/')[-1]
    if net=='GND' or 'unconnected' in net:return 0
    if 'LANE3' in n:return .1 if ref.startswith('TP') else 1.
    if ref.startswith('TP'):return .05
    if n.startswith('SW_'):return 4
    if HS.match(n):return 2.5
    if 'FB' in n:return 2
    if n.startswith(('XIN','XOUT','XTAL')):return 1.5
    if n.startswith('USB_'):return .6
    if n in ('3V3','VBUS_SW','1V8','3V3_AON','VBUS'):return .12 if ref[0]=='C' else .25
    if re.match(r'(0V9|1V2|1V8|3V3)',n):return .5
    return .25
s.weight=weight;s.defside='BF';s.sidepen=.3;s.gap=.1
g=[('U1',k) for k in balls('GND')]
for r,p in P.items():
    if r[0]=='C' and r[1]=='1' and p.net.get('2')=='GND' and int(r[1:])>=124 and '0402' in p.fpn:
        b=balls(p.net['1'].split('/')[-1])
        if b:near(r,('1',[('U1',k) for k in b],3.),('2',g,.4));s.side[r]='B'
for r in P:
    if r[0]=='L' and r[1:].isdigit():s.side[r]='F'
area=lambda r:(lambda b:(b[2]-b[0])*(b[3]-b[1]))(s.geo(P[r],'F',0)[1])
free=[r for r in P if not P[r].fixed];tp=[r for r in free if r.startswith('TP')]
first='L103 U105 L101 U103 L102 U104 L501 L502 U201'.split()
bga=[r for r in free if r in s.target and r[0]=='C' and r not in first]
rest=sorted((r for r in free if r not in tp+first+bga),key=area,reverse=True)
if __name__=='__main__':
    s.auto(first+bga+rest,passes=int(sys.argv[1]) if len(sys.argv)>1 else 6);s.auto(tp,passes=1);s.save(OUT)
    for r in first+['Y303']:print(r,P[r].pos and [round(v,1) if type(v)==float else v for v in P[r].pos])
