"""Wires the placed board: /usr/bin/python3 layout/route.py [rounds]. OVERWRITES all tracks and copper areas in framework_card.kicad_pcb.

Moves the few parts listed in route_fast.py, draws the fast lines from there, lets router.cpp do everything else, then zones_fill.py.
Afterwards run finish_board.py and clean_print.py (see README.md)."""
import sys,os,subprocess,math,collections
import pcbnew
from board_tools import ROOT,mm,vec,OX,OY
import route_fast
ROUNDS=sys.argv[1] if len(sys.argv)>1 else '80'
PATH=ROOT+'/framework_card.kicad_pcb';WORK=os.environ.get('ROUTE_TMP','/tmp');BIN=WORK+'/router'
subprocess.run(['g++','-O3','-march=native','-w','-o',BIN,os.path.dirname(os.path.abspath(__file__))+'/router.cpp'],check=True)
b=pcbnew.LoadBoard(PATH)
for t in list(b.GetTracks()):b.Delete(t)
for z in list(b.Zones()):b.Delete(z)
for r,(x,y,a) in route_fast.MOVES.items():
    f=b.FindFootprintByReference(r);f.SetPosition(vec(OX+x,OY-y));f.SetOrientationDegrees(a)
LAY=['F.Cu','In2.Cu','In3.Cu','B.Cu'];ID={n:b.GetLayerID(n) for n in LAY}
VIA,DRILL=.3,.15;G=.05;CL=.1;WID=[.1,.2,.4,.7]
def cls(net):
    n=net.split('/')[-1]
    if n in ('VBUS','VBUS_C','VBUS_SW','3V3_REG','3V3','1V8_REG','1V8') or n.startswith(('SW_','0V9_CORE')):return 3
    if n.startswith(('3V3_SFP','1V8','VBUS_AON','SFP_DAMP','0V9_AQ')) or n in ('3V3_AON','3V3_AON_REG'):return 2
    if n.startswith(('0V9','1V2','3V3','CLK25_VDD','REFCLK0_VDD','VEFUSE','RP_1V1','USB_SHIELD')):return 1
    return 0
fast=route_fast.board();FN={n for n,*_ in fast.tracks}
nid={};N=lambda n:nid.setdefault(n,len(nid)+1)
X=lambda p:(p.x/1e6-OX,OY-p.y/1e6)
out=[];pins=collections.defaultdict(list)
bb=b.GetBoardEdgesBoundingBox();x0,x1=bb.GetLeft()/1e6-OX-.3,bb.GetRight()/1e6-OX+.3;y1,y0=OY-bb.GetTop()/1e6+.3,OY-bb.GetBottom()/1e6-.3
x0,y0=round(x0/G)*G,round(y0/G)*G;W,H=int(round((x1-x0)/G))+1,int(round((y1-y0)/G))+1
FINE=('U1','J401','U402','J501','R309','C313','C314','C301','C302','C305','C306','C307','C308','Y301')
for f in b.GetFootprints():
    for p in f.Pads():
        q=p.GetBoundingBox();a=(q.GetLeft()/1e6-OX,OY-q.GetBottom()/1e6,q.GetRight()/1e6-OX,OY-q.GetTop()/1e6);d=p.GetDrillSize().x/1e6;n=p.GetNetname()
        npth=p.GetAttribute()==pcbnew.PAD_ATTRIB_NPTH
        ly=(1<<len(LAY))-1 if npth or d else sum(1<<i for i,l in enumerate(LAY) if p.IsOnLayer(ID[l]))
        if not ly:continue
        ci=int(p.GetShape()==pcbnew.PAD_SHAPE_CIRCLE);free=not n or n.startswith('unconnected')
        own=-1 if free else N(n);clr=.2 if npth else .2 if n in FN and f.GetReference() not in FINE else CL
        out.append('P %d %d %d %.4f %.4f %.4f %.4f %.3f %.3f %d'%(own,ly,ci,*a,clr,d/2,int(not d)))
        if not free and n not in FN:pins[n].append((ly,ci,*a,bool(d),f.GetReference()))
ball=lambda x,y:11.3<x<18.7 and 8.3<y<16.7
for n,l,p,q,w in fast.tracks:out.append('T %d %d %.4f %.4f %.4f %.4f %.3f %.3f'%(N(n),LAY.index(l),*p,*q,w,CL if ball(*p) or ball(*q) else .2))
for n,x,y in fast.vias:out.append('V %d %.4f %.4f %.3f'%(N(n),x,y,CL))
for x,y in fast.gnd:out.append('V %d %.4f %.4f %.3f'%(N('GND'),x,y,CL))
for d in b.GetDrawings():
    if d.GetLayer()==pcbnew.Edge_Cuts:out.append('E %.4f %.4f %.4f %.4f .3'%(*X(d.GetStart()),*X(d.GetEnd())))
for x in (x0+.05,x1-.1):
    for y in (y0+.05,y1-.1,-2.):out.append('O %.3f %.3f'%(x,y))
KO=[]
K=lambda layers,via,*r,ro=0:KO.append((layers,r)) or out.append('K %d %d %.3f %.3f %.3f %.3f %d'%(sum(1<<LAY.index(l) for l in layers),via,*r,ro))
# top: nothing under the metal cage except inside the outline of its connector, where the cage is open, nothing under screw heads
for r in ((6.7,-45,23.3,-14.6),(6.7,-14.6,10,-3.9),(20,-14.6,23.3,-3.9),(6.7,-3.9,23.3,-.9)):K(['F.Cu'],0,*r,ro=1)
for x,y in ((3.6,-42.2),(26.4,-42.2),(3.6,-8.3),(26.4,-8.3),(4.1,14.5),(25.9,8.5),(25.9,23.8)):K(['F.Cu'],1,x-2.2,y-2.2,x+2.2,y+2.2,ro=1)
for r in ((24.65,-19.45,26.35,-13.95),(16.75,3.8,18.45,6.8)):K([],1,*r)   # no vias between the contacts of J601 and J602
# underside: where the aluminium tub may touch the board
for r in ((1,-45,2.45,-5.5),(27.55,-45,29,-5.5),(1,-45,6.2,-39.6),(23.8,-45,29,-39.6),(1,-10.9,6.2,-5.5),(23.8,-10.9,29,-5.5),(1,7.9,3.25,22.1),(26.75,6.1,29,27.2),(1,11.9,6.6,17.1),(23.8,6.1,29,11),(24,21.3,29,27.2),(13,-44.7,24,-43.3)):K(['B.Cu'],1,r[0]-.2,r[1]-.2,r[2]+.2,r[3]+.2,ro=1)
for r in ((1.8,22.2,2.6,22.7),(26.2,20.9,26.6,21.1),(3.4,17.2,4.3,18.1),(3.4,11.5,3.6,11.7),(1.8,7.3,2.6,7.7),(22.8,-43.1,23.6,-42.3)):K(['B.Cu'],1,*r,ro=1)
# cage (HCTL drawing, mechanical/README.md): bare bottom plate on the board and rear ends of its side walls, no vias but ground
for r in ((7.6,-45,22.4,-19.3),(7.6,-6.6,8.1,-2.7),(21.9,-6.6,22.4,-2.7)):K([],9999,*r,ro=1)
# the rest of its trace keep-out: as few as possible
for r in ((6.9,-45,23.1,-17.85),(6.9,-17.85,8.9,-2.3),(21.1,-17.85,23.1,-2.3)):K([],40,*r,ro=1)
# ground on In3 as second reference of the pairs on In2
IN3=((9.8,10.8,13.4,11.7),(9.7,10.8,11.1,18.2),(13.7,10.8,15.5,11.7),(13.7,8.6,14.8,11.7),(12.9,7.6,14.8,9.3),(11.7,6.6,13.4,8.4),(11.7,-1.2,13.2,7.6),(14.6,8.3,20.9,9.6),(19.2,7.2,21.1,9.6))
for r in IN3:K(['In3.Cu'],0,*r)
nets=[]
for n,ps in pins.items():
    if n=='GND':
        for i,p in enumerate(ps):
            if not p[6]:nets.append((N(n),1,1,[p],'GND.%d'%i,[1]*4))
    elif len(ps)>1:
        c=cls(n);nets.append((N(n),c,0,sorted(ps,key=lambda p:-(p[4]-p[2])*(p[5]-p[3])),n,[1.2,1.8,.8,1.2] if c>=2 else [1.05,1,1.5,1.05]))
for i,c,pl,ps,name,lc in nets:
    out.append('N %d %d %d %d %s '%(i,c,pl,len(ps),name)+' '.join('%.2f'%v for v in lc));out+=['%d %d %.4f %.4f %.4f %.4f'%p[:6] for p in ps]
open(WORK+'/in.txt','w').write('%d %d %d %.3f %.4f %.4f\n%.3f %.3f %.3f %.3f %.3f %.1f\n%d %s\n%d\n'%(W,H,len(LAY),G,x0,y0,VIA/2,DRILL/2,CL,.2,.25,14,len(WID),' '.join(map(str,WID)),1)+'\n'.join(out)+'\n')
print(W,H,len(nets),'connections',flush=True)
def thin(path):   # mm of main supply track below 0.4 mm, double below 0.2 mm
    s=0
    for line in open(path):
        if line[0]=='U':continue
        v,n=line.rsplit('@',1);v=v.split();q=[(int(v[i]),float(v[i+1]),float(v[i+2]),float(v[i+3])) for i in range(0,len(v),4)]
        if cls(n.strip())==3:s+=sum(math.dist(a[1:3],c[1:3])*(2 if min(a[3],c[3])<.15 else 1) for a,c in zip(q,q[1:]) if a[0]==c[0] and min(a[3],c[3])<.3)
    return s
if ROUNDS!='0':
    # the same task with different settings, all at once: price of narrow supply tracks, price of vias, narrowest main supply (width step).
    # The one without collisions and with the least narrow supply copper wins
    runs=[(.5,.9,2),(.6,.85,2),(.55,.8,2),(.6,.8,2),(.6,.7,2),(.7,.9,2),(.65,.8,2),(.45,.8,2),(.75,.8,2),(.9,.85,2),(.5,.7,1),(.75,.7,1)]
    for p in ps:p.wait()
    res=[]
    for i,q in enumerate(runs):
        bad=int(open(WORK+'/log%d.txt'%i).read().split('best: ')[1].split()[0]);t=thin(WORK+'/out%d.txt'%i);res.append((bad,t,i));print('run',q,'collisions',bad,'narrow supply copper %.1f'%t,flush=True)
    os.replace(WORK+'/out%d.txt'%min(res)[2],WORK+'/out.txt');print('taken',runs[min(res)[2]])
elif not os.environ.get('KEEP'):open(WORK+'/out.txt','w').close()
net={n:b.FindNet(n) for n in nid}
def track(n,l,p,q,w):
    t=pcbnew.PCB_TRACK(b);t.SetStart(vec(OX+p[0],OY-p[1]));t.SetEnd(vec(OX+q[0],OY-q[1]));t.SetWidth(mm(w));t.SetLayer(ID[l]);t.SetNet(net[n]);b.Add(t)
def via(n,x,y):
    t=pcbnew.PCB_VIA(b);t.SetPosition(vec(OX+x,OY-y));t.SetWidth(mm(VIA));t.SetDrill(mm(DRILL));t.SetNet(net[n]);b.Add(t)
for n,l,p,q,w in fast.tracks:track(n,l,p,q,w)
for n,x,y in fast.vias+[('GND',*q) for q in fast.gnd]:via(n,x,y)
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
        j=i+1;d=(round(c[1]-a[1],3),round(c[2]-a[2],3));w=min(a[3],c[3])
        while j<len(nodes)-1 and nodes[j+1][0]==a[0] and (round(nodes[j+1][1]-nodes[j][1],3),round(nodes[j+1][2]-nodes[j][2],3))==d and min(nodes[j+1][3],nodes[j][3])==w:j+=1
        track(n,LAY[a[0]],a[1:3],nodes[j][1:3],w);i=j
print('unfinished:',left)
if not os.environ.get('NOZONES'):
    import zones_fill;zones_fill.fill(b,cls,FN,KO)
pro=open(PATH.replace('.kicad_pcb','.kicad_pro')).read();pcbnew.SaveBoard(PATH,b);open(PATH.replace('.kicad_pcb','.kicad_pro'),'w').write(pro)
