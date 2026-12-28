"""Wires a placed board: route.py daughterboard|mainboard [rounds]. Run place_*.py first (it writes the unwired board).

Fast lines come from route_fast.py, everything else from router.cpp, then ground and supply areas are filled.
OVERWRITES the .kicad_pcb."""
import sys,os,subprocess,math,collections,re
import pcbnew
from board_tools import ROOT,mm,vec,OX,OY
import route_fast
B=sys.argv[1];ROUNDS=sys.argv[2] if len(sys.argv)>2 else '80'
DB=B=='daughterboard';PATH=ROOT+('/daughterboard.kicad_pcb' if DB else '/mainboard/mainboard.kicad_pcb')
WORK=os.environ.get('ROUTE_TMP','/tmp');BIN=WORK+'/router'
subprocess.run(['g++','-O3','-march=native','-w','-o',BIN,os.path.dirname(os.path.abspath(__file__))+'/router.cpp'],check=True)
b=pcbnew.LoadBoard(PATH)
for t in list(b.GetTracks()):b.Delete(t)
for z in list(b.Zones()):b.Delete(z)
LAY=['F.Cu','In2.Cu','In3.Cu','B.Cu'] if DB else ['F.Cu','In2.Cu','B.Cu']
ID={n:b.GetLayerID(n) for n in LAY}
VIA,DRILL=(.3,.15) if DB else (.4,.2)
G=.05;CL=.1 if DB else .11
WID=[.1,.2,.4,.7] if DB else [.12,.2,.4,.7]
def cls(net):
    n=net.split('/')[-1]
    if n in ('VBUS','VBUS_C','VBUS_SW') or n.startswith(('SW_','0V9_CORE')) or n in ('3V3_REG','3V3','1V8_REG'):return 3
    if n.startswith(('3V3_SFP','1V8','VBUS_AON')) or n in ('3V3_AON','3V3_AON_REG','0V9_AQ','0V9_AQ_REG'):return 2 if DB or n!='3V3_AON' else 2
    if n.startswith(('0V9','1V2','3V3','CLK25_VDD','REFCLK0_VDD','VEFUSE','RP_1V1','USB_SHIELD')):return 1
    return 0
fast=getattr(route_fast,B)();FN={n for n,*_ in fast.tracks}
nid={};N=lambda n:nid.setdefault(n,len(nid)+1)
X=lambda p:(p.x/1e6-OX,OY-p.y/1e6)
out=[];pins=collections.defaultdict(list)
bb=b.GetBoardEdgesBoundingBox();x0,x1=bb.GetLeft()/1e6-OX-.3,bb.GetRight()/1e6-OX+.3;y1,y0=OY-bb.GetTop()/1e6+.3,OY-bb.GetBottom()/1e6-.3
x0,y0=round(x0/G)*G,round(y0/G)*G;W,H=int(round((x1-x0)/G))+1,int(round((y1-y0)/G))+1
for f in b.GetFootprints():
    for p in f.Pads():
        q=p.GetBoundingBox();a=(q.GetLeft()/1e6-OX,OY-q.GetBottom()/1e6,q.GetRight()/1e6-OX,OY-q.GetTop()/1e6);d=p.GetDrillSize().x/1e6;n=p.GetNetname()
        ly=sum(1<<i for i,l in enumerate(LAY) if p.IsOnLayer(ID[l])) if p.GetAttribute()!=pcbnew.PAD_ATTRIB_NPTH else (1<<len(LAY))-1
        if d and p.GetAttribute()!=pcbnew.PAD_ATTRIB_NPTH:ly=(1<<len(LAY))-1
        if not ly:continue
        ci=int(p.GetShape()==pcbnew.PAD_SHAPE_CIRCLE);free=not n or n.startswith('unconnected')
        own=-1 if free else N(n);npth=p.GetAttribute()==pcbnew.PAD_ATTRIB_NPTH
        clr=.2 if npth or n in FN else CL
        if n in FN and f.GetReference() in ('U1','P401','J402','J401','U402'):clr=CL
        out.append('P %d %d %d %.4f %.4f %.4f %.4f %.3f %.3f %d'%(own,ly,ci,*a,clr,d/2,int(not d)))
        if not free and n not in FN:pins[n].append((ly,ci,*a,bool(d),f.GetReference()))
for n,l,p,q,w in fast.tracks:
    near=DB and any(-29.2<y<-21.9 and 11.4<x<18.6 for x,y in (p,q));out.append('T %d %d %.4f %.4f %.4f %.4f %.3f %.3f'%(N(n),LAY.index(l),*p,*q,w,CL if near else .15))
for n,x,y in fast.vias:out.append('V %d %.4f %.4f %.3f'%(N(n),x,y,CL))
shp=[d for d in b.GetDrawings() if d.GetLayer()==pcbnew.Edge_Cuts]
for d in shp:out.append('E %.4f %.4f %.4f %.4f .3'%(*X(d.GetStart()),*X(d.GetEnd())))
out.append('O %.3f %.3f'%(x0+.05,y0+.05));out.append('O %.3f %.3f'%(x1-.1,y1-.1));out.append('O %.3f %.3f'%(x0+.05,y1-.1));out.append('O %.3f %.3f'%(x1-.1,y0+.05))
K=lambda layers,via,*r:out.append('K %d %d %.3f %.3f %.3f %.3f 0'%(sum(1<<LAY.index(l) for l in layers),via,*r))
if DB:
    K(['F.Cu'],0,6.7,-46,23.3,-1)                      # no tracks under the metal cage
    # ground on In3 as the reference of the pairs on In2
    for r in ((10.2,-24.8,15.7,-23.6),(10.2,-24.6,11.4,-10.5),(10.4,-12.6,13.3,-7.2),(11.3,-22.1,15.6,-20.3),(16.8,-21.6,17.8,-16.3),(16.5,-24.2,20.9,-22.55),(19.3,-24.2,20.9,-14.7),(18.4,-16.4,20.9,-14.7)):K(['In3.Cu'],0,*r)
else:
    for x,y,d in ((4.1,14.5,4.4),(25.9,8.5,4.4),(25.9,23.8,4.4)):K(['F.Cu','B.Cu'],1,x-d/2,y-d/2,x+d/2,y+d/2)   # screw heads and tub
    for r in ((1,7.7,3.45,22.3),(26.55,6,29,27.3)):K(['B.Cu'],0,*r)                                              # tub rails
    K(['In2.Cu'],0,12.1,25,15,27.8)
if DB:
    for r in ((1,-45,2.55,-5.3),(27.45,-45,29,-5.3),(1,-45,6.3,-39.5),(23.7,-45,29,-39.5),(1,-11,6.3,-5.4),(23.7,-11,29,-5.4)):K(['B.Cu'],0,*r)  # tub ledges and blocks
    for x,y in ((3.6,-42.2),(26.4,-42.2),(3.6,-8.3),(26.4,-8.3)):K(['F.Cu'],0,x-2.2,y-2.2,x+2.2,y+2.2)
nets=[]
LC=[1.15,1,1.1,1] if DB else [1,1.1,1]
for n,ps in pins.items():
    if n=='GND':
        for i,p in enumerate(ps):
            if not p[6]:nets.append((N(n),1,1,[p],'GND.%d'%i))
    elif len(ps)>1:
        c=cls(n);lc=list(LC)
        if DB and c>=2:lc=[1.2,2.0,.8,1.2]             # supplies prefer In3
        elif DB:lc[2]=1.6
        nets.append((N(n),c,0,sorted(ps,key=lambda p:-(p[4]-p[2])*(p[5]-p[3])),n,lc))
for q in nets:
    lc=q[5] if len(q)>5 else LC
    out.append('N %d %d %d %d %s '%(q[0],q[1],q[2],len(q[3]),q[4].replace(' ','_'))+' '.join('%.2f'%v for v in lc));out+=['%d %d %.4f %.4f %.4f %.4f'%p[:6] for p in q[3]]
open(WORK+'/in.txt','w').write('%d %d %d %.3f %.4f %.4f\n%.3f %.3f %.3f %.3f %.3f %.1f\n%d %s\n%d\n'%(W,H,len(LAY),G,x0,y0,VIA/2,DRILL/2,CL,.2,.25,14 if DB else 20,len(WID),' '.join(map(str,WID)),int(DB))+'\n'.join(out)+'\n')
print(W,H,len(nets),'connections');subprocess.run([BIN,WORK+'/in.txt',WORK+'/out.txt',ROUNDS],check=True)
net={n:b.FindNet(n) for n in nid}
def track(n,l,p,q,w):
    t=pcbnew.PCB_TRACK(b);t.SetStart(vec(OX+p[0],OY-p[1]));t.SetEnd(vec(OX+q[0],OY-q[1]));t.SetWidth(mm(w));t.SetLayer(ID[l]);t.SetNet(net[n]);b.Add(t)
def via(n,x,y):
    t=pcbnew.PCB_VIA(b);t.SetPosition(vec(OX+x,OY-y));t.SetWidth(mm(VIA));t.SetDrill(mm(DRILL));t.SetNet(net[n]);b.Add(t)
for n,l,p,q,w in fast.tracks:track(n,l,p,q,w)
for n,x,y in fast.vias:via(n,x,y)
done=set();left=[]
for line in open(WORK+'/out.txt'):
    if line[0]=='U':left.append(line.split()[1:]);continue
    v,name=line.rsplit('@',1);n=name.strip();n='GND' if n.startswith('GND.') else n;v=v.split();nodes=[(int(v[i]),float(v[i+1]),float(v[i+2]),float(v[i+3])) for i in range(0,len(v),4)]
    i=0
    while i<len(nodes)-1:
        a=nodes[i];c=nodes[i+1]
        if a[0]!=c[0]:
            if (n,a[1],a[2]) not in done:done.add((n,a[1],a[2]));via(n,a[1],a[2])
            i+=1;continue
        j=i+1;d=(round(c[1]-a[1],3),round(c[2]-a[2],3));w=c[3]
        while j<len(nodes)-1 and nodes[j+1][0]==a[0] and (round(nodes[j+1][1]-nodes[j][1],3),round(nodes[j+1][2]-nodes[j][2],3))==d and nodes[j+1][3]==w:j+=1
        track(n,LAY[a[0]],a[1:3],nodes[j][1:3],w);i=j
print('unfinished:',left)
import zones_fill;zones_fill.fill(b,DB,net)
b.SetFileName(PATH);pro=open(PATH.replace('.kicad_pcb','.kicad_pro')).read();pcbnew.SaveBoard(PATH,b);open(PATH.replace('.kicad_pcb','.kicad_pro'),'w').write(pro)
