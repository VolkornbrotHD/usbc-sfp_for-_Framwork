"""check_wiring.py [board]: things KiCad's rule check does not look at. Reference plane under the fast lines, ground vias
beside their layer changes, and the voltage drop of the main supplies (0.1 mm grid, 30/35 um copper, 18 um in the vias)."""
import sys,os,math,collections,re
import numpy as np
import pcbnew
P=sys.argv[1] if len(sys.argv)>1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/framework_card.kicad_pcb'
b=pcbnew.LoadBoard(P);CU=['F.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu','B.Cu'];ID=[b.GetLayerID(l) for l in CU];xy=lambda p:(p.x/1e6-100,100-p.y/1e6)
V=lambda x,y:pcbnew.VECTOR2I(int((100+x)*1e6),int((100-y)*1e6))
FAST=re.compile(r'USB_SS_A_|SFP_[TR]DC?_[PN]$|REFCLK0_(OSC_)?[PN]$')
fill=collections.defaultdict(pcbnew.SHAPE_POLY_SET)
for z in b.Zones():
    if not z.GetIsRuleArea():fill[z.GetNetname(),z.GetLayer()].Append(z.GetFilledPolysList(z.GetLayer()))
def plane():
    for net in sorted({t.GetNetname() for t in b.GetTracks() if FAST.search(t.GetNetname())}):
        tot=bad=0;where=[];mmL=sum(t.GetLength()/1e6 for t in b.GetTracks() if t.GetNetname()==net and t.GetClass()!='PCB_VIA')
        for t in b.GetTracks():
            if t.GetNetname()!=net or t.GetClass()=='PCB_VIA':continue
            i=ID.index(t.GetLayer());refs=[ID[k] for k in ((1,) if i==0 else (4,) if i==5 else (1,3))]
            (x0,y0),(x1,y1)=xy(t.GetStart()),xy(t.GetEnd());n=max(1,int(math.dist((x0,y0),(x1,y1))/.05))
            for k in range(n):
                x,y=x0+(x1-x0)*(k+.5)/n,y0+(y1-y0)*(k+.5)/n;w=t.GetWidth()/2e6;tot+=1
                miss=[CU[ID.index(r)] for r in refs if not all(fill['GND',r].Contains(V(x+u,y+v)) for u,v in ((0,0),(w,0),(-w,0),(0,w),(0,-w)))]
                if miss:bad+=1;where.append((round(x,1),round(y,1),miss[0][:3]))
        print('%-34s %6.2f mm, no ground beside it for %.2f mm'%(net,mmL,bad*.05),sorted(set(where),key=lambda q:(q[2],q))[:int(os.environ.get('SHOW','7'))])
        if bad*.05>3:print('  PROBLEM: long stretch without ground')
    g=[xy(t.GetPosition()) for t in b.GetTracks() if t.GetClass()=='PCB_VIA' and t.GetNetname()=='GND']
    for t in b.GetTracks():
        if t.GetClass()=='PCB_VIA' and FAST.search(t.GetNetname()):p=xy(t.GetPosition());print('  via %-32s (%.2f, %.2f) nearest ground vias %s mm'%(t.GetNetname(),*p,' '.join('%.2f'%d for d in sorted(math.dist(p,q) for q in g)[:3])))
def drop(net,src,loads,h=.1):
    code=b.FindNet(net).GetNetCode();x0,y0,W,H=1.,-45.,int(28/h),int(76/h);use=[0,2,3,5];m=np.zeros((4,H,W),bool)
    polys=[]
    for i,l in enumerate(use):
        s=pcbnew.SHAPE_POLY_SET();s.Append(fill[net,ID[l]])
        for t in b.GetTracks():
            if t.GetNetCode()==code and (t.GetClass()=='PCB_VIA' or t.GetLayer()==ID[l]):t.TransformShapeToPolygon(s,ID[l],0,10000,pcbnew.ERROR_INSIDE)
        for f in b.GetFootprints():
            for p in f.Pads():
                if p.GetNetCode()==code and p.IsOnLayer(ID[l]):p.TransformShapeToPolygon(s,ID[l],0,10000,pcbnew.ERROR_INSIDE)
        s.Simplify();bb=s.BBox()
        if not s.OutlineCount():continue
        a,c=xy(bb.GetPosition()),xy(bb.GetEnd())
        for j in range(max(0,int((c[1]-y0)/h)-1),min(H,int((a[1]-y0)/h)+2)):
            for k in range(max(0,int((a[0]-x0)/h)-1),min(W,int((c[0]-x0)/h)+2)):m[i,j,k]=s.Contains(V(x0+(k+.5)*h,y0+(j+.5)*h))
    idx=-np.ones(m.shape,int);idx[m]=np.arange(m.sum());N=m.sum();A=[];B=[];G=[]
    rs=[.0172/35,.0172/30,.0172/30,.0172/35]
    for i in range(4):
        for a,c in ((idx[i,:,:-1],idx[i,:,1:]),(idx[i,:-1],idx[i,1:])):
            q=(a>=0)&(c>=0);A.append(a[q]);B.append(c[q]);G.append(np.full(q.sum(),1/rs[i]))
    z=[0,.26,.51,.79]
    cell=lambda p:(int((p[1]-y0)/h),int((p[0]-x0)/h))
    for t in b.GetTracks():
        if t.GetClass()=='PCB_VIA' and t.GetNetCode()==code:
            j,k=cell(xy(t.GetPosition()));l=[i for i in range(4) if m[i,j,k]]
            for a,c in zip(l,l[1:]):A.append([idx[a,j,k]]);B.append([idx[c,j,k]]);G.append([1/(.0172*(z[c]-z[a])*1e3/(math.pi*150*18))])
    A,B,G=np.concatenate(A),np.concatenate(B),np.concatenate(G)
    def padcells(ref,num):
        p=b.FindFootprintByReference(ref).FindPadByNumber(num);assert p.GetNetCode()==code,(ref,num,p.GetNetname());i=0 if p.IsOnLayer(ID[0]) else 3;s=pcbnew.SHAPE_POLY_SET();p.TransformShapeToPolygon(s,p.GetLayer() if 0 else ID[use[i]],0,10000,pcbnew.ERROR_INSIDE);q=[]
        c=xy(p.GetPosition());R=int(1.5/h)
        for j in range(cell(c)[0]-R*2,cell(c)[0]+R*2):
            for k in range(cell(c)[1]-R,cell(c)[1]+R):
                if 0<=j<H and 0<=k<W and m[i,j,k] and s.Contains(V(x0+(k+.5)*h,y0+(j+.5)*h)):q.append(idx[i,j,k])
        return q or [idx[(i,*cell(c))]]
    D=np.zeros(N);np.add.at(D,A,G);np.add.at(D,B,G);I=np.zeros(N)
    for s in src:D[padcells(*s)]+=1e5
    for r,n,i in loads:c=padcells(r,n);I[c]-=i/len(c)
    f=lambda x:D*x-np.bincount(A,G*x[B],N)-np.bincount(B,G*x[A],N)
    x=np.zeros(N);r=I-f(x);Mi=1/np.maximum(D,1e-9);zz=Mi*r;p=zz.copy();rz=r@zz
    for it in range(20000):
        q=f(p);al=rz/(p@q);x+=al*p;r-=al*q
        if abs(r).max()<1e-7:break
        zz=Mi*r;n2=r@zz;p=zz+n2/rz*p;rz=n2
    cur=np.abs(x[A]-x[B])*G;vm=len(cur)-sum(1 for t in b.GetTracks() if t.GetClass()=='PCB_VIA' and t.GetNetCode()==code)*3
    print('%-13s %.2f A  worst drop %.1f mV  '%(net,-I.sum(),-1e3*x.min())+'  '.join('%s.%s %.1f'%(r,n,-1e3*x[padcells(r,n)].mean()) for r,n,i in loads)+'   strongest track current %.2f A/mm'%(np.sort(cur[G>1000])[-40:].min()/h if (G>1000).any() else 0))
if __name__=='__main__':
    plane()
    balls=lambda n:[('U1',p.GetNumber()) for p in b.FindFootprintByReference('U1').Pads() if p.GetNetname()==n]
    # upstream's worst case: 1.03 A from VBUS with a 1.5 W module, FPGA core 0.6 A
    drop('VBUS_C',[('J401',n) for n in ('A4','A9','B4','B9')],[('FB401','1',1.03)])
    drop('VBUS',[('FB401','2')],[('U101','1',.95),('D101','2',.1)])
    drop('VBUS_SW',[('U101','6')],[('U103','4',.7),('U104','4',.2),('U105','4',.15)])
    drop('3V3_REG',[('L101','2')],[('R115','1',.95)]);drop('3V3',[('R115','2')],[('U501','1',.5),('FB104','1',.05),('FB105','1',.1),('U106','1',.08),('FB301','1',.1),('FB303','1',.01)])
    drop('0V9_CORE_REG',[('L103','2')],[('R117','1',.6)]);c=balls('0V9_CORE');drop('0V9_CORE',[('R117','2')],[(*k,.6/len(c)) for k in c],.05)
    drop('1V8_REG',[('L102','2')],[('R116','1',.45)]);drop('1V8',[('R116','2')],[('U107','1',.2),('U108','1',.1),('U109','1',.02),('U1','F12',.1)],.05)
    c=balls('0V9_AQ');drop('0V9_AQ',[('R119','2')],[(*k,.05) for k in c]);drop('1V8_SDS',[('R118','2')],[(*k,.035) for k in balls('1V8_SDS')],.05);drop('0V9_TQ',[('R120','2')],[('U1','B4',.1)],.05)
    drop('3V3_SFP',[('U501','6')],[('L501','1',.33),('L502','1',.33)]);drop('3V3_SFP_T',[('L501','2')],[('J501','16',.33)]);drop('3V3_SFP_R',[('L502','2')],[('J501','15',.33)],.05)
