"""check_board.py daughterboard | mainboard/mainboard. Reads the saved board back: nets against the schematic, fit inside the outline, distances of the fast links."""
import pcbnew,math,re,sys,os
H=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));B=sys.argv[1];b=pcbnew.LoadBoard(H+'/'+B+'.kicad_pcb');t=open(H+'/layout/'+os.path.basename(B)+'.net').read();t=t[t.index('(nets'):]
want={(r,p):re.search(r'\(name "([^"]*)"',n).group(1) for n in re.split(r'\n\t\t\(net\b',t)[1:] for r,p in re.findall(r'\(ref "([^"]+)"\)\s*\(pin "([^"]+)"',n)}
got={(f.GetReference(),p.GetNumber()):p.GetNetname() for f in b.GetFootprints() for p in f.Pads() if p.GetNumber() and p.GetNetname()}
bad=[k for k in set(want)|set(got) if want.get(k)!=got.get(k)];print('pads',len(got),'net differences',len(bad),bad[:5])
o=pcbnew.SHAPE_POLY_SET();b.GetBoardPolygonOutlines(o,True)
out=[(f.GetReference(),p.GetNumber()) for f in b.GetFootprints() for p in f.Pads() if not o.Contains(p.GetPosition())];print('pads outside the board',out)
def d(a,c):
    n=want[a];A=b.FindFootprintByReference(a[0]).FindPadByNumber(a[1]).GetPosition();C=b.FindFootprintByReference(c[0]).FindPadByNumber(c[1]).GetPosition();return math.hypot(A.x-C.x,A.y-C.y)/1e6
for net in sorted(set(want.values())):
    if re.search(r'USB_SS_A|SFP_[TR]D|REFCLK0_(P|N|OSC)',net):
        q=[k for k in want if want[k]==net];q=[min((x for x in q if x[0]==r),key=lambda x:0) for r in {x[0] for x in q}]
        print(net,' '.join('%s-%s %.1f'%(x[0],y[0],d(x,y)) for i,x in enumerate(q) for y in q[i+1:]))
far=[]
u=b.FindFootprintByReference('U1') or b.FindFootprintByReference('U601')
for p in u.Pads():
    n=p.GetNetname()
    if re.match(r'(0V9|1V|3V3|RP_1V1)',n.split('/')[-1]):
        c=[math.hypot(p.GetPosition().x-q.GetPosition().x,p.GetPosition().y-q.GetPosition().y)/1e6 for f in b.GetFootprints() if f.GetReference()[0]=='C' for q in f.Pads() if q.GetNetname()==n]
        far.append((round(min(c),1),n,p.GetNumber()) if c else (99,n,p.GetNumber()))
print('supply ball to nearest capacitor, worst first',sorted(far,reverse=True)[:8])
