"""The fast lines of both boards, drawn by hand (card coordinates in mm, y towards the plug). Used by route.py.

w: track width, p: distance of the two track centres. Outer layers run over solid ground on 3313 prepreg, widths from
upstream's docs/stackup.md (JLCPCB's calculator). In2.Cu runs over the GND part of In3.Cu, 0.109 mm away; its widths come
from our own field calculation (good to a few per cent, checked against the outer-layer values), not from JLCPCB."""
import math
USB_OUT=(.14,.29);SFP_OUT=(.125,.325);USB_IN=(.12,.30);R100_IN=(.10,.30)
def offset(c,d):
    """polyline moved by d to the left, corners mitred"""
    o=[]
    for i,(x,y) in enumerate(c):
        ns=[]
        for a,b in ((i-1,i),(i,i+1)):
            if a>=0 and b<len(c):
                dx,dy=c[b][0]-c[a][0],c[b][1]-c[a][1];l=math.hypot(dx,dy);ns.append((-dy/l,dx/l))
        if len(ns)==1:n=ns[0]
        else:
            s=(ns[0][0]+ns[1][0],ns[0][1]+ns[1][1]);k=2/(s[0]**2+s[1]**2);n=(s[0]*k,s[1]*k)
        o.append((x+n[0]*d,y+n[1]*d))
    return o
class Fast:
    def __init__(s):s.tracks=[];s.vias=[]
    def t(s,net,layer,w,*pts):
        for a,b in zip(pts,pts[1:]):
            if math.dist(a,b)>1e-4:s.tracks.append((net,layer,a,b,w))
    def v(s,net,x,y):s.vias.append((net,x,y))
    def pair(s,left,right,layer,geo,centre,l0=(),l1=(),r0=(),r1=()):
        """left/right as seen along the centre line; l0, l1: extra points before and after for the left line"""
        w,p=geo;s.t(left,layer,w,*l0,*offset(centre,p/2),*l1);s.t(right,layer,w,*r0,*offset(centre,-p/2),*r1)
    def bumps(s,net,a,b,h,n,top=.2):
        """n outward 45 degree detours of height h (to the left when positive) on the straight track that contains a to b"""
        i=next(i for i,(m,l,p,q,w) in enumerate(s.tracks) if m==net and all(abs(math.dist(p,x)+math.dist(x,q)-math.dist(p,q))<1e-3 for x in (a,b)))
        m,l,p,q,w=s.tracks.pop(i);L=math.dist(a,b);u=((b[0]-a[0])/L,(b[1]-a[1])/L);g=(-u[1]*h/abs(h),u[0]*h/abs(h));h=abs(h);step=L/n;pts=[p]
        assert step>=2*h+top
        for k in range(n):
            o=k*step
            for d,e in ((o,0),(o+h,h),(o+h+top,h),(o+2*h+top,0)):pts.append((a[0]+u[0]*d+g[0]*e,a[1]+u[1]*d+g[1]*e))
        s.t(m,l,w,*pts,q)
def daughterboard():
    f=Fast();T='/fpga_serdes_clk/'
    # SFP+ receive: balls A10/A11 on the underside round the cage leg, capacitors C306/C308, up into the pads of J501
    P,N=T+'SFP_RD_P',T+'SFP_RD_N'
    f.pair(N,P,'B.Cu',SFP_OUT,[(13.95,-21.6),(20.1,-21.6),(20.45,-21.25),(20.45,-12.5),(18.0,-10.05),(18.0,-9.3)],
           [(13.25,-22.25),(13.25,-21.6),(13.4125,-21.4375)],[(17.55,-9.0),(17.55,-8.38)],[(13.75,-22.25),(13.75,-21.93),(13.9175,-21.7625)],[(18.47,-9.0),(18.47,-8.38)])
    f.t('SFP_RDC_N','B.Cu',.125,(17.55,-7.42),(17.6,-7.2),(17.6,-5.75));f.v('SFP_RDC_N',17.6,-5.75)
    f.t('SFP_RDC_P','B.Cu',.125,(18.47,-7.42),(18.47,-4.85),(18.2,-4.58),(16.8,-4.58));f.v('SFP_RDC_P',16.8,-4.58)
    # SFP+ transmit: balls B8/C8, on In2 through the free ball row E, capacitors C305/C307, J501
    P,N=T+'SFP_TD_P',T+'SFP_TD_N'
    f.v(P,14.75,-22.75);f.t(N,'B.Cu',.125,(14.75,-23.25),(15.25,-23.75));f.v(N,15.25,-23.75)
    f.pair(N,P,'In2.Cu',R100_IN,[(14.5,-24.25),(11.1,-24.25),(10.75,-23.9),(10.75,-12.4),(12.375,-10.775),(12.375,-8.75)],
           [(15.25,-23.75),(15.25,-24.25),(15.1,-24.4)],[(11.95,-8.475),(11.95,-7.48)],[(14.75,-22.75),(14.75,-23.95),(14.6,-24.1)],[(12.8,-8.475),(12.8,-7.48)])
    f.v(N,11.95,-7.48);f.v(P,12.8,-7.48)
    f.t('SFP_TDC_N','B.Cu',.125,(11.95,-6.52),(12.0,-6.3),(12.0,-5.75));f.v('SFP_TDC_N',12.0,-5.75)
    f.t('SFP_TDC_P','B.Cu',.125,(12.8,-6.52),(12.8,-5.75));f.v('SFP_TDC_P',12.8,-5.75)
    # USB 3 receive: balls A1/A2, In2, connector pins 3/5
    P,N='USB_SS_A_RX_P','USB_SS_A_RX_N'
    f.v(P,17.75,-22.25);f.v(N,18.25,-22.25)
    f.pair(P,N,'In2.Cu',USB_IN,[(17.3,-21.1),(17.3,-17.6)],[(17.75,-22.25),(17.75,-22.0),(17.15,-21.4)],[(17.15,-16.97)],[(18.25,-22.25),(18.25,-22.1),(17.45,-21.3)],[(17.45,-16.55)])
    f.v(P,17.15,-16.97);f.v(N,17.45,-16.55);f.t(P,'B.Cu',.14,(17.15,-16.97),(16.36,-16.95));f.t(N,'B.Cu',.14,(17.45,-16.55),(16.36,-16.55))
    # USB 3 transmit: balls B3/C3, In2 along the free ball row D and round the cage leg, capacitors C301/C302, pins 9/11
    P,N=T+'USB_SS_A_TX_P',T+'USB_SS_A_TX_N'
    f.v(P,17.25,-22.75);f.t(N,'B.Cu',.14,(17.25,-23.25),(16.75,-23.75));f.v(N,16.75,-23.75)
    f.pair(P,N,'In2.Cu',USB_IN,[(17.5,-23.75),(20.1,-23.75),(20.45,-23.4),(20.45,-16.9)],
           [(17.25,-22.75),(17.25,-23.45),(17.4,-23.6)],[(20.3,-16.3),(19.95,-15.95),(18.68,-15.95)],[(16.75,-23.75),(16.9,-23.9)],[(20.6,-15.4),(20.25,-15.05),(18.68,-15.05)])
    f.v(P,18.68,-15.95);f.v(N,18.68,-15.05)
    f.t('USB_SS_A_TXC_P','B.Cu',.14,(17.72,-15.95),(17.3,-15.95),(17.1,-15.75),(16.36,-15.75));f.t('USB_SS_A_TXC_N','B.Cu',.14,(17.72,-15.05),(17.3,-15.05),(17.0,-15.35),(16.36,-15.35))
    # equal lengths inside each pair (the USB pairs together with the mainboard)
    f.bumps(T+'SFP_RD_N',(20.2875,-19.0),(20.2875,-12.8),.67,4);f.bumps(T+'SFP_RD_N',(15.0,-21.4375),(15.6,-21.4375),.2,1,.1)
    f.bumps(T+'SFP_TD_P',(10.9,-22.0),(10.9,-18.0),-.6,2)
    f.bumps(T+'USB_SS_A_TX_P',(18.0,-23.6),(20.0,-23.6),.8,1);f.bumps(T+'USB_SS_A_TX_P',(20.3,-19.0),(20.3,-17.1),.7,1)
    # 125 MHz reference clock
    P,N=T+'REFCLK0_P',T+'REFCLK0_N';w=.1
    f.v(N,15.25,-22.25);f.t(N,'In2.Cu',w,(15.25,-22.25),(15.25,-21.62),(14.95,-21.32),(12.29,-21.32),(12.05,-21.56));f.v(N,12.05,-21.56)
    f.v(P,14.75,-22.25);f.t(P,'In2.Cu',w,(14.75,-22.25),(14.75,-21.92),(14.47,-21.64),(13.0,-21.64),(12.72,-21.92),(11.9,-21.92),(11.6,-21.62),(11.6,-20.54));f.v(P,11.6,-20.54)
    f.t(P,'B.Cu',.125,(12.05,-20.54),(11.33,-20.54));f.t(N,'B.Cu',.125,(12.05,-21.56),(11.33,-21.56))
    f.t(T+'REFCLK0_OSC_P','B.Cu',.125,(10.37,-20.54),(9.85,-20.54),(9.6,-20.79),(9.6,-22.2),(9.07,-22.73),(8.1,-22.73))
    f.t(T+'REFCLK0_OSC_N','B.Cu',.125,(10.37,-21.56),(9.925,-21.56),(9.925,-23.5),(9.425,-24.0),(8.1,-24.0))
    return f
def mainboard():
    f=Fast();U='/usbc_front/'
    P,N=U+'USB_SS_A_RX_P',U+'USB_SS_A_RX_N'
    f.pair(P,N,'F.Cu',USB_OUT,[(14.7,-16.2),(14.7,-5.9),(12.5,-3.7),(12.5,23.2)],[(16.54,-16.95),(14.805,-16.95),(14.555,-16.7)],[(12.4,23.245),(12.4,24.82)],
           [(16.54,-16.55),(15.095,-16.55),(14.845,-16.3)],[(12.9,23.455),(12.9,24.82)])
    f.t(P,'F.Cu',.14,(12.4,24.82),(12.4,26.6),(12.75,26.95),(12.75,27.46));f.t(N,'F.Cu',.14,(12.9,24.82),(12.9,26.6),(13.25,26.95),(13.25,27.46))
    P,N=U+'USB_SS_A_TXC_P',U+'USB_SS_A_TXC_N'
    f.pair(P,N,'F.Cu',USB_OUT,[(15.5,-15.0),(15.5,-5.57),(13.3,-3.37),(13.3,22.2),(14.15,23.05),(14.15,23.3)],[(16.54,-15.75),(15.605,-15.75),(15.355,-15.5)],[(13.9,23.405),(13.9,24.82),(13.9,25.6)],
           [(16.54,-15.35),(15.895,-15.35),(15.645,-15.1)],[(14.4,23.405),(14.4,24.82),(14.4,25.6)])
    f.v(P,13.9,25.6);f.v(N,14.4,25.6)
    f.t(P,'B.Cu',.14,(13.9,25.6),(13.9,25.75),(12.75,26.9),(12.75,27.46));f.t(N,'B.Cu',.14,(14.4,25.6),(14.4,25.75),(13.25,26.9),(13.25,27.46))
    return f
def lengths(f):
    r={}
    for n,l,a,b,w in f.tracks:r[n]=r.get(n,0)+math.dist(a,b)
    return r
if __name__=='__main__':
    d,m=lengths(daughterboard()),lengths(mainboard());T='/fpga_serdes_clk/';U='/usbc_front/'
    for name,sets in (('SFP+ receive',[(T+'SFP_RD_%s','SFP_RDC_%s')]),('SFP+ transmit',[(T+'SFP_TD_%s','SFP_TDC_%s')]),('USB receive',[('USB_SS_A_RX_%s',U+'USB_SS_A_RX_%s')]),
                      ('USB transmit',[(T+'USB_SS_A_TX_%s','USB_SS_A_TXC_%s',U+'USB_SS_A_TXC_%s')]),('Reference clock',[(T+'REFCLK0_%s',T+'REFCLK0_OSC_%s')])):
        l=[sum(d.get(n%s,0)+(m.get(n%s,0) if n.startswith(U) else 0) for n in sets[0]) for s in 'PN'];print('%-16s P %.2f  N %.2f  difference %.2f mm'%(name,*l,abs(l[0]-l[1])))
