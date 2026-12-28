"""clean_print.py board.kicad_pcb: fits the board to JLCPCB's limits after route.py and finish_board.py.

Printed lines 0.15 mm wide and 0.15 mm away from solder pads (lines are cut, pin 1 marks are pushed aside), the outer
pads of the USB-C plug 0.2 mm away from the board edge, no loose pieces in the copper areas."""
import pcbnew,sys,math
P=sys.argv[1];b=pcbnew.LoadBoard(P);mm=lambda v:int(round(v*1e6));GAP=.155;W=.15;n=dict(cut=0,moved=0,circles=0,trimmed=0,loose=0)
edge=[d for d in b.GetDrawings() if d.GetLayer()==pcbnew.Edge_Cuts]
# outer pads of the plug: cut the side towards the edge of the tongue (x 111.95 to 118.05)
for p in b.FindFootprintByReference('J401').Pads():
    q=p.GetBoundingBox();l,r=q.GetLeft()/1e6,q.GetRight()/1e6;L,R=max(l,111.95+.205),min(r,118.05-.205)
    if (L,R)!=(l,r) and p.GetNumber() in ('A1','A12','B1','B12'):
        s=p.GetSize();horizontal=round(p.GetOrientation().AsDegrees())%180==0
        s=pcbnew.VECTOR2I(mm(R-L),s.y) if horizontal else pcbnew.VECTOR2I(s.x,mm(R-L));y=p.GetPosition().y
        p.SetSize(pcbnew.F_Cu,s) if hasattr(p,'Padstack') else p.SetSize(s)
        p.SetPosition(pcbnew.VECTOR2I(mm((L+R)/2),y));n['trimmed']+=1
pads={0:pcbnew.SHAPE_POLY_SET(),1:pcbnew.SHAPE_POLY_SET()}
for f in b.GetFootprints():
    for p in f.Pads():
        for k,cu in ((0,pcbnew.F_Cu),(1,pcbnew.B_Cu)):
            if p.IsOnLayer(cu) or p.GetDrillSize().x:p.TransformShapeToPolygon(pads[k],cu,0,mm(.005),pcbnew.ERROR_OUTSIDE)
for s in pads.values():s.Simplify()
out=pcbnew.SHAPE_POLY_SET();b.GetBoardPolygonOutlines(out,True);out.Deflate(mm(.2),pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS,mm(.005))
def free(k,x,y,r):   # centre of a round pen of radius r
    v=pcbnew.VECTOR2I(mm(x),mm(y));return not pads[k].Collide(v,mm(r+GAP)) and out.Contains(v)
for g in list(b.FindFootprintByReference('J502').GraphicalItems()):   # the cage outline runs through its neighbours' marks
    if g.GetLayer()==pcbnew.F_SilkS:b.FindFootprintByReference('J502').Delete(g)
for f in b.GetFootprints():
    for g in list(f.GraphicalItems()):
        if g.GetLayer() not in (pcbnew.F_SilkS,pcbnew.B_SilkS) or g.GetClass()!='PCB_SHAPE':continue
        k=int(g.GetLayer()==pcbnew.B_SilkS);t=g.GetShape()
        if t==pcbnew.SHAPE_T_SEGMENT:
            g.SetWidth(mm(W));a,c=g.GetStart(),g.GetEnd();a=(a.x/1e6,a.y/1e6);c=(c.x/1e6,c.y/1e6);N=max(2,int(math.dist(a,c)/.02));run=[];best=[]
            for i in range(N+1):
                q=(a[0]+(c[0]-a[0])*i/N,a[1]+(c[1]-a[1])*i/N)
                if free(k,*q,W/2):run.append(q)
                else:best.append(run);run=[]
            best=[r for r in best+[run] if len(r)>1 and math.dist(r[0],r[-1])>=.2]
            if len(best)==1 and len(best[0])==N+1:continue
            n['cut']+=1
            for r in best:
                h=g.Duplicate() if len(best)>1 and r is not best[0] else g
                h=h.Cast() if hasattr(h,'Cast') else h
                h.SetStart(pcbnew.VECTOR2I(mm(r[0][0]),mm(r[0][1])));h.SetEnd(pcbnew.VECTOR2I(mm(r[-1][0]),mm(r[-1][1])))
                if h is not g and h.m_Uuid.AsString()!=g.m_Uuid.AsString():f.Add(h)
            if not best:f.Delete(g)
        elif t==pcbnew.SHAPE_T_CIRCLE:
            g.SetWidth(mm(W));m=g.GetCenter();r=g.GetRadius()/1e6
            for _ in range(20):
                if all(free(k,m.x/1e6+r*math.cos(i*math.pi/18),m.y/1e6+r*math.sin(i*math.pi/18),W/2) for i in range(36)):break
                r+=.01
            if abs(r-g.GetRadius()/1e6)>1e-3:g.SetRadius(mm(r));n['circles']+=1
        elif t==pcbnew.SHAPE_T_POLY:
            s=pcbnew.SHAPE_POLY_SET(g.GetPolyShape());w=g.GetWidth()/2e6
            def ok(u,v):
                q=pcbnew.SHAPE_POLY_SET(s);q.Move(pcbnew.VECTOR2I(mm(u),mm(v)))
                e=pcbnew.SHAPE_POLY_SET(q);e.Inflate(mm(GAP+w),pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS,mm(.005));e.BooleanIntersection(pads[k]);return e.Area()==0
            if ok(0,0):continue
            for r in [i*.02 for i in range(1,60)]:
                z=[(r*math.cos(i*math.pi/16),r*math.sin(i*math.pi/16)) for i in range(32)];z=[q for q in z if ok(*q)]
                if z:g.Move(pcbnew.VECTOR2I(mm(z[0][0]),mm(z[0][1])));n['moved']+=1;print('pin 1 mark',f.GetReference(),'moved %.2f mm'%r);break
            else:print('no room for the mark of',f.GetReference())
# supply areas that touch nothing of their net
for z in list(b.Zones()):
    if z.GetIsRuleArea() or z.GetNetname()=='GND':continue
    l=z.GetLayer();q=z.GetFilledPolysList(l);c=z.GetNetCode()
    hit=any(t.GetNetCode()==c and t.IsOnLayer(l) and q.Collide(t.GetEffectiveShape(l)) for t in b.GetTracks()) or any(p.GetNetCode()==c and p.IsOnLayer(l) and q.Collide(p.GetEffectiveShape(l)) for f in b.GetFootprints() for p in f.Pads())
    if not hit:b.Delete(z);n['loose']+=1
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pro=open(P.replace('.kicad_pcb','.kicad_pro')).read();pcbnew.SaveBoard(P,b);open(P.replace('.kicad_pcb','.kicad_pro'),'w').write(pro);print(n)
