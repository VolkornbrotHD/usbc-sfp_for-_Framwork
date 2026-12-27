"""Small placement helper on top of KiCad's own Python module (run with /usr/bin/python3).

Copied from leia's SFP-Framwork-13 project (layout/board_tools.py), part heights changed.
Card coordinates in mm: x 0..30 across, +y towards the USB-C plug,
seen from above. In the KiCad files that is X = 100 + x, Y = 100 - y."""
import json,re,os,math,random,collections
import numpy as np
import pcbnew
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));KFP='/usr/share/kicad/footprints/'
mm=pcbnew.FromMM;vec=lambda x,y:pcbnew.VECTOR2I(mm(float(x)),mm(float(y)))
OX,OY=100.,100.
HEIGHT={'0402':.6,'0603':.95,'0805':1.25,'FNR4030':3.0,'SOIC-8':2.16,'D_SOD-123FL':1.1,'D_SOD-123':1.35,'SOD-882':.5,'SOT-23':1.45,'USON':.6,'MBGA':1.35,'QFN':.9,
 'CO53D6':1.4,'SX3M':1.2,'3225':1.0,'TestPoint':0,'Tag-Connect':0,'DF40':1.5,'USB_C':1.2,'SFP':9.7,'MountingHole':1.6}   # typical maximum per package, not read from every data sheet
CY=.045   # KiCad's courtyard polygons come out half a line width larger than drawn
def tree(s):
    st=[[]]
    for x in re.findall(r'"(?:\\.|[^"\\])*"|\(|\)|[^\s()]+',s):
        if x=='(':st.append([])
        elif x==')':y=st.pop();st[-1].append(y)
        else:st[-1].append(x.strip('"'))
    return st[0][0]
get=lambda n,k:next((c for c in n if isinstance(c,list) and c and c[0]==k),None)
def nearest(X,Y,pts):
    X=X.astype(np.float32);Y=Y.astype(np.float32);m=None
    for u,v in set((round(a,2),round(b,2)) for a,b in pts):
        d=(X-u)**2+(Y-v)**2;m=d if m is None else np.minimum(m,d)
    return np.sqrt(m)
class Part:pass
class Layout:
    def __init__(s,net,libs,outline,thick,layers=6):
        s.b=pcbnew.BOARD();s.b.SetCopperLayerCount(layers);s.b.GetDesignSettings().SetBoardThickness(mm(thick))
        t=tree(open(net).read());s.parts={};s.keep=[];s.ring=[];s.half={};s.cache={};s.side={};s.rots={};s.target={};s.rnd=random.Random(1)
        pin={}
        s.netpads=collections.defaultdict(list)
        for n in get(t,'nets')[1:]:
            name=get(n,'name')[1];ni=pcbnew.NETINFO_ITEM(s.b,name);s.b.Add(ni)
            for c in n:
                if isinstance(c,list) and c[0]=='node':pin[get(c,'ref')[1],get(c,'pin')[1]]=(name,ni)
        for c in get(t,'components')[1:]:
            p=Part();p.ref=get(c,'ref')[1];p.val=get(c,'value')[1];f=get(c,'footprint')
            if not f:continue
            l,n=f[1].split(':');p.fpn=n;fp=pcbnew.FootprintLoad(libs.get(l,KFP+l+'.pretty'),n);assert fp,(p.ref,f)
            fp.SetFPID(pcbnew.LIB_ID(l,n));fp.SetReference(p.ref);fp.SetValue(p.val)
            sp=get(c,'sheetpath');ts=get(c,'tstamps')[1:];fp.SetPath(pcbnew.KIID_PATH(get(sp,'tstamps')[1]+ts[0]))
            fp.SetSheetname(get(sp,'names')[1])
            fl=get(c,'fields')
            for q in fl[1:] if fl else []:
                if get(q,'name')[1]=='LCSC' and len(q)>2 and isinstance(q[2],str):fp.SetField('LCSC',q[2]);fp.GetField('LCSC').SetVisible(False);p.lcsc=q[2]
            pr=[get(x,'name')[1] for x in c if isinstance(x,list) and x[0]=='property'];p.dnp='dnp' in pr
            if p.dnp:fp.SetDNP(True)
            s.b.Add(fp);p.fp=fp
            if any(getattr(g,'GetText',lambda:'')()=='${REFERENCE}' for g in fp.GraphicalItems()):fp.Reference().SetVisible(False)
            p.pads={}
            for pad in fp.Pads():
                k=(p.ref,pad.GetNumber())
                if k in pin:pad.SetNet(pin[k][1])
                elif pad.GetNumber():print('pad without net',k)
            p.net={k[1]:v[0] for k,v in pin.items() if k[0]==p.ref}
            p.h=next(v for k,v in HEIGHT.items() if k in n);p.geo={};p.pos=None;p.fixed=False
            s.parts[p.ref]=p
        xs=[a for a,b in outline];ys=[b for a,b in outline];s.outline=outline
        s.x0,s.x1,s.y0,s.y1=min(xs),max(xs),min(ys),max(ys)
        pts=outline+outline[:1]
        for a,b in zip(pts,pts[1:]):
            g=pcbnew.PCB_SHAPE(s.b,pcbnew.SHAPE_T_SEGMENT);g.SetStart(vec(OX+a[0],OY-a[1]));g.SetEnd(vec(OX+b[0],OY-b[1]));g.SetLayer(pcbnew.Edge_Cuts);g.SetWidth(mm(.05));s.b.Add(g)
        s.gx=np.arange(s.x0,s.x1+.01,.1);s.gy=np.arange(s.y0,s.y1+.01,.1)
    def geo(s,p,side,rot):
        """pad offsets and courtyard box relative to the footprint origin, card axes"""
        k=(side,rot)
        if k not in p.geo:
            f=p.fp;f.SetPosition(vec(0,0))
            if f.IsFlipped()!=(side=='B'):f.Flip(vec(0,0),pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
            f.SetOrientationDegrees(rot);pads=[(q.GetNumber(),q.GetPosition().x/1e6,-q.GetPosition().y/1e6) for q in f.Pads()]
            f.BuildCourtyardCaches();c=f.GetCourtyard(pcbnew.B_CrtYd if side=='B' else pcbnew.F_CrtYd)
            if c.OutlineCount():
                b=c.BBox();box=(b.GetLeft()/1e6+CY,-b.GetBottom()/1e6+CY,b.GetRight()/1e6-CY,-b.GetTop()/1e6-CY)
            else:xx=[a for _,a,b in pads];yy=[b for _,a,b in pads];box=(min(xx)-.6,min(yy)-.6,max(xx)+.6,max(yy)+.6)
            if p.ref in s.half:box=(-s.half[p.ref],)*2+(s.half[p.ref],)*2
            p.geo[k]=(pads,box)
        return p.geo[k]
    def put(s,ref,x,y,rot,side,fixed=True):
        p=s.parts[ref];s.geo(p,side,rot);p.pos=(x,y,rot,side);p.fixed=fixed
    def padpos(s,ref,num=None,net=None):
        p=s.parts[ref];x,y,r,sd=p.pos;return [(x+a,y+b) for n,a,b in s.geo(p,sd,r)[0] if (num is None or n==num) and (net is None or p.net.get(n)==net)]
    def box(s,ref):
        p=s.parts[ref];x,y,r,sd=p.pos;b=s.geo(p,sd,r)[1];return (x+b[0],y+b[1],x+b[2],y+b[3])
    def keepout(s,side,x0,y0,x1,y1,h=-1,why=''):
        """no part higher than h in this box"""
        for q in side:s.keep.append((q,x0,y0,x1,y1,h,why))
    def feasible(s,p,side,rot,gap=0.):
        _,b=s.geo(p,side,rot);k=tuple(round(v,3) for v in b)
        if k not in s.cache:
            X,Y=np.meshgrid(s.gx,s.gy);ok=np.ones_like(X,bool)
            for fx in (0,.5,1):
                for fy in (0,.5,1):ok&=s.inside(X+b[0]-.16+fx*(b[2]-b[0]+.32),Y+b[1]-.16+fy*(b[3]-b[1]+.32))
            s.cache[k]=ok
        ok=s.cache[k].copy()
        def block(x0,y0,x1,y1):
            i0=np.searchsorted(s.gx,x0-b[2]+1e-6);i1=np.searchsorted(s.gx,x1-b[0]-1e-6);j0=np.searchsorted(s.gy,y0-b[3]+1e-6);j1=np.searchsorted(s.gy,y1-b[1]-1e-6)
            ok[j0:j1,i0:i1]=False
        for q,x0,y0,x1,y1,h,_ in s.keep:
            if (q==side or 'PinHeader' in p.fpn) and p.h>h:block(x0,y0,x1,y1)
        # Tag-Connect locating holes go through the board, so they also block the other side
        for o in s.parts.values():
            if o is not p and o.pos and o.pos[3]!=side:
                for x,y in s.holes(o,o.pos[3],o.pos[2]):block(o.pos[0]+x-.75,o.pos[1]+y-.75,o.pos[0]+x+.75,o.pos[1]+y+.75)
                c=s.box(o.ref)
                for x,y in s.holes(p,side,rot):
                    i=np.abs(s.gx+x-(c[0]+c[2])/2)<(c[2]-c[0])/2+.75;j=np.abs(s.gy+y-(c[1]+c[3])/2)<(c[3]-c[1])/2+.75;ok[np.ix_(j,i)]=False
        for q,x0,y0,x1,y1,only in s.ring:
            if q==side and only not in p.fpn:block(x0,y0,x1,y1)
        for o in s.parts.values():
            if o is not p and o.pos and (o.pos[3]==side or 'PinHeader' in p.fpn or 'PinHeader' in o.fpn or 'ThermalVias' in o.fpn) and o.ref not in s.nocourt:
                c=s.box(o.ref) if o.pos[3]==side or 'PinHeader' in o.fpn+p.fpn else (o.pos[0]-1.4,o.pos[1]-1.4,o.pos[0]+1.4,o.pos[1]+1.4);block(c[0]-gap,c[1]-gap,c[2]+gap,c[3]+gap)
        return ok
    nocourt=()
    def holes(s,p,side,rot):return [(x,y) for n,x,y in s.geo(p,side,rot)[0] if not n] if 'Tag-Connect' in p.fpn else []
    def inside(s,X,Y):
        r=np.zeros(X.shape,bool);P=s.outline
        for (xa,ya),(xb,yb) in zip(P,P[1:]+P[:1]):
            if ya==yb:continue
            c=((ya>Y)!=(yb>Y))&(X<(xb-xa)*(Y-ya)/(yb-ya)+xa);r^=c
        return r
    def cost(s,p,side,rot,X,Y):
        c=np.zeros_like(X);pads=s.geo(p,side,rot)[0]
        for (num,targets,w) in s.target.get(p.ref,[]):
            pts=[]
            for t in targets:
                if isinstance(t[0],str):pts+=s.padpos(*t) if s.parts[t[0]].pos else []
                else:pts.append(t)
            if not pts:continue
            for n,a,b in pads:
                if num is None or n==num:c+=w*nearest(X+a,Y+b,pts)
                if num is None:break
        for n,a,b in pads:
            net=p.net.get(n)
            if not net:continue
            w=s.weight(net,p.ref)
            if not w:continue
            pts=[q for o in s.parts.values() if o is not p and o.pos and net in o.net.values() for q in s.padpos(o.ref,net=net)]
            if pts:c+=w*nearest(X+a,Y+b,pts)
        return c+(0 if side==s.side.get(p.ref,s.defside)[0] else s.sidepen)
    gap=0.;sidepen=2.5;defside='B'
    def place(s,ref,quiet=False):
        p=s.parts[ref];best=None;old=p.pos;p.pos=None
        for side in s.side.get(ref,s.defside):
            for rot in s.rots.get(ref,(0,90,180,270)):
                ok=s.feasible(p,side,rot,s.gap)
                if not ok.any():continue
                J,I=np.nonzero(ok);X=s.gx[I];Y=s.gy[J];c=s.cost(p,side,rot,X,Y);j=int(np.argmin(c))
                if best is None or c[j]<best[0]-1e-9:best=(c[j],float(X[j]),float(Y[j]),rot,side)
        if best is None:
            p.pos=old
            pass
            return None
        p.pos=best[1:];return best[0]
    def auto(s,order,passes=3):
        for r in order:s.place(r)
        for k in range(passes):
            q=[r for r in order];s.rnd.shuffle(q);t=0
            for r in q:t+=s.place(r) or 0
            print('pass',k,'cost %.0f'%t,'unplaced',[r for r in order if not s.parts[r].pos])
    def keep_from(s,path):
        """parts that the saved board already has stay where they are; returns their names"""
        r=[]
        for f in pcbnew.LoadBoard(path).GetFootprints():
            p=s.parts.get(f.GetReference())
            if p and f.GetFPIDAsString().split(':')[-1]==p.fpn:
                q=f.GetPosition();s.put(p.ref,round(q.x/1e6-OX,4),round(OY-q.y/1e6,4),f.GetOrientationDegrees(),'B' if f.IsFlipped() else 'F',p.fixed);r.append(p.ref)
        return r
    def hole(s,ref,x,y,d,pad=None):
        """bare non-plated hole, board only"""
        f=pcbnew.FOOTPRINT(s.b);f.SetReference(ref);f.SetValue('hole');f.Value().SetVisible(False);f.Reference().SetVisible(False);f.SetAttributes(pcbnew.FP_BOARD_ONLY|pcbnew.FP_EXCLUDE_FROM_BOM|pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        q=pcbnew.PAD(f);q.SetShape(pcbnew.PAD_SHAPE_CIRCLE);q.SetAttribute(pcbnew.PAD_ATTRIB_NPTH);q.SetSize(vec(d,d));q.SetDrillSize(vec(d,d));q.SetLayerSet(q.UnplatedHoleMask());f.Add(q)
        f.SetPosition(vec(OX+x,OY-y));s.b.Add(f)
    def text(s,t,x,y,layer=pcbnew.Cmts_User,size=1.):
        g=pcbnew.PCB_TEXT(s.b);g.SetText(t);g.SetPosition(vec(OX+x,OY-y));g.SetLayer(layer);g.SetTextSize(vec(size,size));g.SetTextThickness(mm(size*.15));s.b.Add(g)
    def save(s,path):
        for p in s.parts.values():
            f=p.fp
            if not p.pos:x,y,r,sd=s.x1+8,s.y1,0,'F';print('left outside the board:',p.ref)
            else:x,y,r,sd=p.pos
            if f.IsFlipped()!=(sd=='B'):f.Flip(f.GetPosition(),pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
            f.SetOrientationDegrees(r);f.SetPosition(vec(OX+x,OY-y));f.Value().SetVisible(False)
            t=f.Reference();t.SetTextSize(vec(.5,.5));t.SetTextThickness(mm(.08));t.SetLayer(pcbnew.B_Fab if sd=='B' else pcbnew.F_Fab);t.SetPosition(f.GetPosition())
        s.b.SetFileName(path);pro=path.replace('.kicad_pcb','.kicad_pro');old=json.load(open(pro));pcbnew.SaveBoard(path,s.b)
        # starting rules for a fine-pitch multilayer board; to be compared with JLCPCB's limits before routing
        old.setdefault('board',{}).setdefault('design_settings',{})['rules']={'min_clearance':.1,'min_copper_edge_clearance':.3,'min_track_width':.1,'min_via_diameter':.4,'min_through_hole_diameter':.2,'min_via_annular_width':.1}
        old['net_settings']={'classes':[{'name':'Default','clearance':.1,'track_width':.12,'via_diameter':.45,'via_drill':.2,'priority':2147483647}],'meta':{'version':4}}
        json.dump(old,open(pro,'w'),indent=1)
    def wire(s,nets=None):
        """longest distance from each named net's pads to their neighbour, for a quick look"""
        out=[]
        for net in nets:
            pts=[(r,q) for r,p in s.parts.items() if p.pos and net in p.net.values() for q in s.padpos(r,net=net)]
            if len(pts)>1:out.append((net,round(sum(min(math.dist(a[1],b[1]) for b in pts if b[0]!=a[0]) for a in pts[:1])+0,1),[r for r,_ in pts]))
        return out
