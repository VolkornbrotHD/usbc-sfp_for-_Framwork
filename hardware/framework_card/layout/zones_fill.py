"""Copper areas: ground on all six layers, supply areas grown around the supply tracks, extra vias for both. Called by route.py."""
import math,collections
import numpy as np
import pcbnew
from board_tools import mm,vec,OX,OY
CU=['F.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu','B.Cu']
GROW={3:1.3,2:.7,1:.35}
def rect(x0,y0,x1,y1):
    p=pcbnew.SHAPE_POLY_SET();p.NewOutline()
    for x,y in ((x0,y0),(x1,y0),(x1,y1),(x0,y1)):p.Append(vec(OX+x,OY-y))
    return p
def zone(b,net,layer,poly,prio,clr,name,pads):
    for i in range(poly.OutlineCount()):
        z=pcbnew.ZONE(b);z.SetLayer(layer);z.SetNet(net);q=pcbnew.SHAPE_POLY_SET();q.AddOutline(poly.Outline(i));[q.AddHole(poly.Hole(i,h),0) for h in range(poly.HoleCount(i))];z.SetOutline(q);q.thisown=False
        z.SetAssignedPriority(prio);z.SetLocalClearance(mm(clr));z.SetMinThickness(mm(.12));z.SetPadConnection(pads);z.SetThermalReliefGap(mm(.15));z.SetThermalReliefSpokeWidth(mm(.2))
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS);z.SetZoneName(name);b.Add(z)
class Free:
    """where another 0.3/0.15 mm via fits"""
    def __init__(s,b):
        s.seg=[];s.box=[];s.hol=[]
        for t in b.GetTracks():
            if t.GetClass()=='PCB_VIA':s.hole(t.GetPosition().x/1e6-OX,OY-t.GetPosition().y/1e6,t.GetDrill()/2e6,t.GetNetCode(),.15)
            else:a,c=t.GetStart(),t.GetEnd();s.seg.append((a.x/1e6-OX,OY-a.y/1e6,c.x/1e6-OX,OY-c.y/1e6,t.GetWidth()/2e6,t.GetNetCode()))
        for f in b.GetFootprints():
            for p in f.Pads():
                q=p.GetBoundingBox();th=p.GetDrillSize().x>0
                s.box.append((q.GetLeft()/1e6-OX,OY-q.GetBottom()/1e6,q.GetRight()/1e6-OX,OY-q.GetTop()/1e6,p.GetNetCode() or -1,.36 if th else .3))
                if th:s.hol.append((p.GetPosition().x/1e6-OX,OY-p.GetPosition().y/1e6,p.GetDrillSize().x/2e6))
            for z in f.Zones():
                if z.GetIsRuleArea():q=z.GetBoundingBox();s.box.append((q.GetLeft()/1e6-OX,OY-q.GetBottom()/1e6,q.GetRight()/1e6-OX,OY-q.GetTop()/1e6,-1,.2))
        s.out=pcbnew.SHAPE_POLY_SET();b.GetBoardPolygonOutlines(s.out,True);s.out.Deflate(mm(.5),pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS,mm(.01));s.pack()
    def hole(s,x,y,r,net,cu):s.hol.append((x,y,r));s.seg.append((x,y,x,y,cu,net))
    def pack(s):s.S=np.array(s.seg);s.B=np.array(s.box);s.H=np.array(s.hol)
    def ok(s,x,y,net):
        if not s.out.Contains(vec(OX+x,OY-y)):return False
        if (np.hypot(s.H[:,0]-x,s.H[:,1]-y)-s.H[:,2]-.075<.255).any():return False
        q=s.B;d=np.hypot(np.maximum(np.maximum(q[:,0]-x,x-q[:,2]),0),np.maximum(np.maximum(q[:,1]-y,y-q[:,3]),0))
        if ((d<q[:,5])&(q[:,4]!=net)).any() or (d<.16).any():return False      # not in soldered pads either
        q=s.S;dx,dy=q[:,2]-q[:,0],q[:,3]-q[:,1];l=dx*dx+dy*dy;t=np.clip(((x-q[:,0])*dx+(y-q[:,1])*dy)/np.where(l>0,l,1),0,1)
        d=np.hypot(x-q[:,0]-t*dx,y-q[:,1]-t*dy)-q[:,4];return not ((d<.28)&(q[:,5]!=net)).any()
def fill(b,cls,FN,KO):   # KO: (layers, rectangle) without supply copper: under cage, screw heads and tub, beside the In2 pairs
    gnd=b.FindNet('GND');out=pcbnew.SHAPE_POLY_SET();b.GetBoardPolygonOutlines(out,True)
    for l in CU:zone(b,gnd,b.GetLayerID(l),out,0,.15,l+' GND',pcbnew.ZONE_CONNECTION_THERMAL)
    fast=collections.defaultdict(pcbnew.SHAPE_POLY_SET);sup=collections.defaultdict(pcbnew.SHAPE_POLY_SET);cn={}
    for t in b.GetTracks():
        n=t.GetNetname();via=t.GetClass()=='PCB_VIA'
        for l in ([b.GetLayerID(x) for x in CU] if via else [t.GetLayer()]):
            if n in FN:t.TransformShapeToPolygon(fast[l],l,mm(.3),mm(.01),pcbnew.ERROR_OUTSIDE)
            elif n!='GND' and cls(n) and b.GetLayerName(l) not in ('In1.Cu','In4.Cu'):
                if via and b.GetLayerName(l)=='In2.Cu':continue
                g=GROW[cls(n)];g=min(g,.4) if b.GetLayerName(l)=='In2.Cu' else g;t.TransformShapeToPolygon(sup[n,l],l,mm(g),mm(.01),pcbnew.ERROR_OUTSIDE);cn[n]=cls(n)
    order=sorted(cn,key=lambda n:(cn[n],n))
    for (n,l),p in sup.items():
        p.Simplify();p.BooleanSubtract(fast[l])
        for ls,r in KO:
            if b.GetLayerName(l) in ls:p.BooleanSubtract(rect(*r))
        p.BooleanIntersection(out);zone(b,b.FindNet(n),l,p,1+(len(order)-order.index(n) if cn[n]<3 else 200+order.index(n)),.12,b.GetLayerName(l)+' '+n.split('/')[-1],pcbnew.ZONE_CONNECTION_FULL)
    f=pcbnew.ZONE_FILLER(b);f.Fill(b.Zones())
    fr=Free(b);area=collections.defaultdict(list)
    for z in b.Zones():area[z.GetNetname()].append((z.GetLayer(),z.GetFilledPolysList(z.GetLayer())))
    def on(n,x,y):return {l for l,p in area[n] if p.Contains(vec(OX+x,OY-y))}
    def add(n,x,y):
        t=pcbnew.PCB_VIA(b);t.SetPosition(vec(OX+x,OY-y));t.SetWidth(mm(.3));t.SetDrill(mm(.15));t.SetNet(b.FindNet(n));b.Add(t);fr.hole(x,y,.075,t.GetNetCode(),.15);fr.pack()
    cnt=collections.Counter();vias=[(t.GetNetname(),t.GetPosition().x/1e6-OX,OY-t.GetPosition().y/1e6) for t in b.GetTracks() if t.GetClass()=='PCB_VIA']
    for n,x,y in vias:
        if n in cn and cn[n]>1:
            k=0;c=b.FindNet(n).GetNetCode()
            for r in (.45,.9,1.3):
                for i in range(int(6.3*r/.45)):
                    a=i*.45/r;u,v=round(x+r*math.cos(a),2),round(y+r*math.sin(a),2)
                    if k<{3:5,2:2}[cn[n]] and not any(q[0]-.2<u<q[2]+.2 and q[1]-.2<v<q[3]+.2 for ls,q in KO if not ls or ls==['B.Cu'] or q[2]-q[0]<4.5) and len(on(n,u,v))>1 and fr.ok(u,v,c):add(n,u,v);k+=1
            cnt[n]+=k
    g=gnd.GetNetCode()
    # ground beside every layer change of a fast line, then all over the board
    for n,x,y in vias:
        if n in FN:
            k=0
            for r in (.5,.65,.8):
                for i in range(16):
                    u,v=round(x+r*math.cos(i*math.pi/8),2),round(y+r*math.sin(i*math.pi/8),2)
                    if k<2 and fr.ok(u,v,g):add('GND',u,v);k+=1
            cnt['GND beside '+n.split('/')[-1]]+=k
    for y in np.arange(-44,30,1.6):
        for x in np.arange(1.9,28.4,1.6):
            for u,v in ((0,0),(.4,0),(-.4,0),(0,.4),(0,-.4)):
                if fr.ok(round(x+u,2),round(y+v,2),g):add('GND',round(x+u,2),round(y+v,2));cnt['GND']+=1;break
    print('extra vias',dict(cnt));f.Fill(b.Zones())
