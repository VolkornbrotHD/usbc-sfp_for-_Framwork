"""finish_board.py board.kicad_pcb netlist.net: copies the text fields (part numbers, descriptions) and the "not in the parts list" flags from the schematic
to the footprints and removes the printed lines of resistors, capacitors and ferrites (they touch the pads). Leaves
positions, wiring and copper areas alone."""
import pcbnew,re,sys
P,N=sys.argv[1:3];t=open(N).read();b=pcbnew.LoadBoard(P)
t=t[t.index('(components'):t.index('(libparts')];lines=0;fields=0;flags=0
for c in re.split(r'\n\t\t\(comp\b',t)[1:]:
    f=b.FindFootprintByReference(re.search(r'\(ref "([^"]+)"\)',c).group(1))
    if not f:continue
    for n,v in re.findall(r'\(field\s*\(name "([^"]+)"\)\s*(?:"((?:[^"\\]|\\.)*)")?\s*\)',c):
        if n in ('Footprint','Reference','Value'):continue
        f.SetField(n,v.replace('\\"','"'));fields+=1
        for q in f.GetFields():
            if q.GetName()==n:q.SetVisible(False);q.SetLayer(pcbnew.B_Fab if f.IsFlipped() else pcbnew.F_Fab)
    ex='(name "exclude_from_bom")' in c
    if f.IsExcludedFromBOM()!=ex:f.SetExcludedFromBOM(ex);flags+=1
    if re.match(r'(R|C|FB)\d',f.GetReference()):
        for g in list(f.GraphicalItems()):
            if g.GetLayer() in (pcbnew.F_SilkS,pcbnew.B_SilkS):f.Delete(g);lines+=1
pcbnew.SaveBoard(P,b);print('fields',fields,'flags',flags,'printed lines removed',lines)
