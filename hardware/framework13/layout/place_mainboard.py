"""Placement of the mainboard, no wiring. OVERWRITES ../mainboard/mainboard.kicad_pcb.
Outline, screw holes, tongue and height limits are those of leia's SFP-Framwork-13 mainboard, except the plug's position.
F = top (faces the card lid and the daughterboard), B = underside."""
import sys,re
from board_tools import *
OUT=ROOT+'/mainboard/mainboard.kicad_pcb'
E=1.5;yt=-19.4;y0=1.6;ys=28.0   # plug 0.5 mm further in than on SFP-Framwork-13, as on Framework's own card; its cut-out 10 mm wide, as there
OUTL=[(2+E,y0),(9,y0),(9,yt+E),(9+E,yt),(21-E,yt),(21,yt+E),(21,y0),(28-E,y0),(28,y0+E),(28,26.9-E),(28-E,26.9),(23.9,26.9),(23.9,30.4-E),(23.9-E,30.4),(20,30.4),(20,ys),
 (18.05,ys),(18.05,ys+.96),(11.95,ys+.96),(11.95,ys),(10,ys),(10,30.4),(6.1+E,30.4),(6.1,30.4-E),(6.1,26.9),(2+E,26.9),(2,26.9-E),(2,y0+E)]
s=Layout(ROOT+'/layout/mainboard.net',{'usbc_sfp':ROOT+'/lib/usbc_sfp.pretty'},OUTL,.8,4)
for i,(x,y) in enumerate([(4.1,14.5),(25.9,8.5),(25.9,23.8)]):
    s.hole('H%d'%(i+1),x,y,2.2);s.keepout('F',x-2.4,y-2.4,x+2.4,y+2.4,why='screw head')
for i,x in enumerate((10.2,15,19.8)):s.hole('H%d'%(i+4),x,-3,1.9)
s.keepout('FB',8,-25,22,1.65,why='tongue')
s.keepout('F',0,-30,30,40,1.4,'card lid')
for x0,y0_,x1,y1 in ((1,7.9,3.25,22.1),(26.75,6.1,29,27.2),(1,11.9,6.6,17.1),(23.8,6.1,29,11),(24,21.3,29,27.2),(9.9,11.9,20.1,22.1)):s.keepout('B',x0,y0_,x1,y1,why='tub support')
s.keepout('B',0,26.9,30,31,1.4,'plug end floor')
s.keepout('FB',10.6,25.7,19.4,30,why='USB-C plug')
s.put('J401',15,ys,0,'F')
s.put('J402',15,-11.55,90,'F')
if s.padpos('J402','1')[0][1]>s.padpos('J402','59')[0][1]:s.put('J402',15,-11.55,270,'F')
P=s.parts
s.keepout('F',11.3,1.6,14.3,26,why='USB 3 lines')
s.put('U402',13.4,24.4,90,'F')      # USB 3 protection, in line with the USB 3 lines
near=lambda r,*t:s.target.setdefault(r,[]).extend(t)
def weight(net,ref):
    n=net.split('/')[-1]
    if net=='GND' or 'unconnected' in net:return 0
    if ref.startswith('TP'):return .05
    if n.startswith('USB_SS'):return 3.
    if n.startswith(('XIN','XOUT','XTAL')):return 2.
    if n=='VBUS_C':return 1.5
    if n.startswith(('USB_','QSPI','FLASH')):return .8
    if n in ('3V3_AON','VBUS'):return .15
    return .3
s.weight=weight;s.defside='FB';s.gap=.1;s.sidepen=.3
near('U401',(None,[('J401','A6')],1.))
for r in ('J601','J602'):s.side[r]='F'      # programming contacts reachable with the lids off
usb=['U401','D401','FB401','D402','R401','C401','C402','R407','C403']
# RP2040 supply pins, one capacitor each, in the order of the pins round the chip
pins=[k for k,n in P['U601'].net.items() if n.split('/')[-1] in ('3V3_AON','1V1_MCU','1V1') or '1V1' in n]
print('RP2040 supply pins',{k:P['U601'].net[k] for k in pins})
area=lambda r:(lambda b:(b[2]-b[0])*(b[3]-b[1]))(s.geo(P[r],'F',0)[1])
caps=[r for r in P if r[:2]=='C6' and P[r].net.get('2')=='GND']
for r in caps:
    n=P[r].net['1'];c=[k for k in pins if P['U601'].net[k]==n]
    if c:
        same=[q for q in caps if P[q].net['1']==n];near(r,('1',[('U601',c[same.index(r)%len(c)])],2.))
big=['U601','J601','U602','J602','Y601']
tp=[r for r in P if r.startswith('TP')]
rest=sorted((r for r in P if not P[r].fixed and r not in usb+big+caps+tp),key=area,reverse=True)
if __name__=='__main__':
    s.auto(usb[:1]+big+usb[1:]+caps+rest,passes=6);s.auto(tp,passes=1);s.save(OUT)
    for r in usb+big:print(r,P[r].pos and [round(v,1) if type(v)==float else v for v in P[r].pos])
