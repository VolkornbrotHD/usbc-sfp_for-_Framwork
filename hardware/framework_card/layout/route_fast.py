"""The fast lines of the single board, drawn by hand (card coordinates in mm, y towards the plug). Used by route.py.

Stack JLC060811-3313. (w, p): track width, distance of the two track centres. Outer layers: JLCPCB's calculator.
In2.Cu (0.1 mm core to the ground on In1.Cu, 0.218 mm to the ground on In3.Cu): our own field calculation, good to about 1 %."""
import math
USB_OUT=(.132,.282);R100_OUT=(.115,.315);USB_IN=(.10,.30);R100_IN=(.09,.39)
# parts that moved for the wiring: ref -> x, y, rotation
MOVES={'R204':(11.2,19.4,90),'C301':(9.95,19.1,90),'C302':(10.85,19.1,90),'R203':(12.0,18.5,90),
       # status LEDs where the lid has its light holes (place_board.py)
       'D704':(24.4,-23.1,0),'D703':(26.9,-26.25,0),'D702':(24.4,-29.4,0),'D701':(26.9,-32.55,0),
       'C314':(19.65,8.92,-90),'C313':(20.5,8.92,-90),'R309':(20.07,7.45,180),'C310':(21.95,7.9,0),'R302':(22.0,9.0,180),'TP303':(23.4,7.9,0),'TP302':(23.45,9.1,0),
       'C141':(15.4,12.1,0),'C128':(15.85,10.35,-90),'C126':(11.7,10.15,180),'C135':(13.85,8.8,0),
       # room for vias in the second row of FPGA balls
       'C139':(11.55,11.7,90),'C130':(11.6,13.7,90),'C131':(13.3,11.8,0),'C152':(11.25,15.2,180),'C158':(11.7,16.4,180),'R201':(9.3,14.8,180),'R207':(9.3,15.9,180),'R202':(9.3,17.0,180),
       'C145':(18.4,13.1,-90),'C142':(18.85,11.63,0),'C144':(16.7,13.8,180),'C163':(18.35,15.3,-90),'C149':(15.15,15.7,90),'C127':(13.85,10.45,-90),
       'C125':(18.34,10.35,90),'C136':(19.15,10.1,90),'R607':(20.45,10.5,0),'C134':(12.11,9.1,180),'C137':(12.2,8.0,180),'C154':(15.3,13.38,90)}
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
        """n detours of height h (to the left when positive) at 45 degrees on the straight track that contains a to b"""
        i=next(i for i,(m,l,p,q,w) in enumerate(s.tracks) if m==net and all(abs(math.dist(p,x)+math.dist(x,q)-math.dist(p,q))<2e-3 for x in (a,b)))
        m,l,p,q,w=s.tracks.pop(i);L=math.dist(a,b);u=((b[0]-a[0])/L,(b[1]-a[1])/L);g=(-u[1]*h/abs(h),u[0]*h/abs(h));h=abs(h);step=L/n;pts=[p]
        assert step>=2*h+top,(net,step,h)
        for k in range(n):
            o=k*step
            for d,e in ((o,0),(o+h,h),(o+h+top,h),(o+2*h+top,0)):pts.append((a[0]+u[0]*d+g[0]*e,a[1]+u[1]*d+g[1]*e))
        s.t(m,l,w,*pts,q)
T='/fpga_serdes_clk/'
PAIRS={'USB receive':['USB_SS_A_RX_%s'],'USB transmit':[T+'USB_SS_A_TX_%s','USB_SS_A_TXC_%s'],'SFP+ receive':[T+'SFP_RD_%s','SFP_RDC_%s'],
       'SFP+ transmit':[T+'SFP_TD_%s','SFP_TDC_%s'],'Reference clock':[T+'REFCLK0_%s',T+'REFCLK0_OSC_%s']}
def board():
    f=Fast()
    # USB 3 receive: plug A2/A3 (top) - U402 - balls A2/A1, all on the underside except the last 2 mm
    P,N='USB_SS_A_RX_P','USB_SS_A_RX_N'
    f.pair(P,N,'B.Cu',USB_OUT,[(12.0,9.3),(12.0,9.2),(11.7,8.9),(8.7,8.9),(8.3,9.3),(8.3,19.6),(11.85,23.15),(11.85,23.3)],
           [(12.25,9.75),(12.25,9.42)],[(11.6,23.45),(11.6,24.62),(11.6,25.35)],[(11.75,9.75),(11.75,9.42)],[(12.1,23.45),(12.1,24.62),(12.1,25.35)])
    f.v(P,11.6,25.35);f.v(N,12.1,25.35)
    f.pair(P,N,'F.Cu',USB_OUT,[(11.85,25.75),(13.0,26.9),(13.0,27.1)],[(11.6,25.35),(11.6,25.65)],[(12.75,27.25),(12.75,27.6)],[(12.1,25.35),(12.1,25.65)],[(13.25,27.25),(13.25,27.6)])
    # USB 3 transmit: balls B3/C3, inner layer along the free ball row D, C301/C302, U402, plug B11/B10
    P,N=T+'USB_SS_A_TX_P',T+'USB_SS_A_TX_N'
    f.v(P,12.75,10.25);f.t(N,'B.Cu',.132,(12.75,10.75),(13.17,11.17));f.v(N,13.17,11.17)
    f.pair(P,N,'In2.Cu',USB_IN,[(12.45,11.25),(10.8,11.25),(10.4,11.65),(10.4,17.35)],
           [(12.75,10.25),(12.75,10.95),(12.6,11.1)],[(9.95,17.65),(9.95,18.05)],[(13.17,11.17),(12.94,11.4)],[(10.85,17.65),(10.85,18.05)])
    f.v(P,9.95,18.05);f.v(N,10.85,18.05);f.t(P,'B.Cu',.132,(9.95,18.05),(9.95,18.62));f.t(N,'B.Cu',.132,(10.85,18.05),(10.85,18.62))
    P,N='USB_SS_A_TXC_P','USB_SS_A_TXC_N'
    f.pair(P,N,'B.Cu',USB_OUT,[(10.4,20.2),(10.4,20.3),(13.35,23.25),(13.35,23.35)],[(9.95,19.58),(9.95,19.9)],[(13.1,23.45),(13.1,24.62)],[(10.85,19.58),(10.85,19.9)],[(13.6,23.45),(13.6,24.62)])
    f.pair(P,N,'B.Cu',USB_OUT,[(13.35,25.1),(13.35,25.6),(13.0,25.95),(13.0,27.1)],[(13.1,24.62),(13.1,25.0)],[(12.75,27.25),(12.75,27.6)],[(13.6,24.62),(13.6,25.0)],[(13.25,27.25),(13.25,27.6)])
    # SFP+ receive: balls A10/A11 straight down on the underside, between the holes of J602, C306/C308, up into the pads of J501
    P,N=T+'SFP_RD_P',T+'SFP_RD_N'
    f.pair(N,P,'B.Cu',R100_OUT,[(16.5,9.35),(16.5,6.3),(15.45,5.25),(15.45,1.2),(17.2,-.55),(17.2,-1.0)],[(16.75,9.75),(16.75,9.45)],[(17.65,-1.5),(17.65,-2.12)],[(16.25,9.75),(16.25,9.45)],[(16.75,-1.3),(16.75,-2.12)])
    f.t('SFP_RDC_P','B.Cu',.115,(16.75,-3.08),(16.8,-3.3),(16.8,-4.25));f.v('SFP_RDC_P',16.8,-4.25)
    f.t('SFP_RDC_N','B.Cu',.115,(17.65,-3.08),(17.6,-3.3),(17.6,-4.25));f.v('SFP_RDC_N',17.6,-4.25)
    # SFP+ transmit: balls B8/C8, inner layer: into the middle of the FPGA and out along the free ball column 6, C305/C307, J501
    P,N=T+'SFP_TD_P',T+'SFP_TD_N';w,n=R100_IN[0],.36
    f.v(P,15.25,10.25);f.t(N,'B.Cu',.115,(15.25,10.75),(15.25,11.43));f.v(N,15.25,11.43)
    f.t(P,'In2.Cu',w,(15.25,10.25),(15.25,10.9),(15.08,11.07),(14.6,11.07),(14.43,10.9),(14.43,9.3))
    f.t(N,'In2.Cu',w,(15.25,11.43),(14.3,11.43),(14.07,11.2),(14.07,9.3))
    f.pair(P,N,'In2.Cu',R100_IN,[(14.25,9.2),(14.25,9.0),(12.45,7.2),(12.45,-.7)],[(14.43,9.3)],[(12.9,-1.0),(12.9,-1.35)],[(14.07,9.3)],[(12.0,-1.0),(12.0,-1.35)])
    f.v(P,12.9,-1.35);f.v(N,12.0,-1.35);f.t(P,'B.Cu',.115,(12.9,-1.35),(12.9,-2.12));f.t(N,'B.Cu',.115,(12.0,-1.35),(12.0,-2.12))
    f.t('SFP_TDC_P','B.Cu',.115,(12.9,-3.08),(12.8,-3.3),(12.8,-4.25));f.v('SFP_TDC_P',12.8,-4.25)
    f.t('SFP_TDC_N','B.Cu',.115,(12.0,-3.08),(12.0,-4.25));f.v('SFP_TDC_N',12.0,-4.25)
    # 125 MHz reference clock: balls A8/A7, inner layer under the receive pair, R309 (not fitted), C313/C314, Y301
    P,N=T+'REFCLK0_P',T+'REFCLK0_N'
    f.t(N,'B.Cu',.115,(14.75,9.75),(14.75,8.8),(14.9,8.65));f.v(N,14.9,8.65);f.t(P,'B.Cu',.115,(15.25,9.75),(15.25,9.09),(15.3,9.04));f.v(P,15.3,9.04)
    f.t(N,'In2.Cu',w,(14.9,8.65),(19.2,8.65),(19.56,8.29),(19.56,7.45));f.v(N,19.56,7.45)
    f.t(P,'In2.Cu',w,(15.3,9.04),(19.9,9.04),(20.58,8.36),(20.58,7.45));f.v(P,20.58,7.45)
    f.t(N,'B.Cu',.115,(19.56,7.45),(19.65,8.44));f.t(P,'B.Cu',.115,(20.58,7.45),(20.5,8.44))
    f.t(T+'REFCLK0_OSC_N','B.Cu',.115,(19.65,9.4),(19.5,9.62),(19.5,12.1),(19.8,12.4),(20.4,12.4));f.t(T+'REFCLK0_OSC_P','B.Cu',.115,(20.5,9.4),(20.4,11.13))
    # ground vias beside the layer changes
    f.gnd=[(10.4,18.05),(17.2,-3.75),(12.4,-3.75),(12.45,-1.35)]
    # equal lengths inside each pair
    f.bumps('USB_SS_A_RX_N',(8.441,10.0),(8.441,14.0),-.244,4);f.bumps(T+'USB_SS_A_TX_N',(10.55,12.2),(10.55,13.0),-.18,1)
    f.bumps(T+'SFP_TD_P',(12.645,5.5),(12.645,2.5),.25,3)
    f.bumps(P,(15.6,9.04),(19.6,9.04),.33,5,.1);f.bumps(P,(20.58,8.3),(20.58,7.57),.31,1,.1)
    return f
def lengths(f):
    r={}
    for n,l,a,b,w in f.tracks:r[n]=r.get(n,0)+math.dist(a,b)
    return r
def report(f):
    l=lengths(f)
    for name,sets in PAIRS.items():
        q=[sum(l[n%s] for n in sets) for s in 'PN'];print('%-16s P %.2f  N %.2f  P-N %+.2f mm   '%(name,*q,q[0]-q[1])+'  '.join('%s %+.2f'%(n%'x',l[n%'P']-l[n%'N']) for n in sets))
if __name__=='__main__':report(board())
