"""Ground areas on all layers. Supply areas are added on top of the wide supply tracks by route.py's nets."""
import pcbnew
from board_tools import mm,vec,OX,OY
def zone(b,net,layer,pts,prio,clr=.15,minw=.12,name=''):
    z=pcbnew.ZONE(b);z.SetLayer(b.GetLayerID(layer));z.SetNet(net);o=z.Outline();o.NewOutline()
    for x,y in pts:o.Append(vec(OX+x,OY-y))
    z.SetAssignedPriority(prio);z.SetLocalClearance(mm(clr));z.SetMinThickness(mm(minw));z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)
    z.SetThermalReliefGap(mm(.2));z.SetThermalReliefSpokeWidth(mm(.25));z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS);z.SetZoneName(name);b.Add(z);return z
def fill(b,DB,net):
    bb=b.GetBoardEdgesBoundingBox();x0,x1=bb.GetLeft()/1e6-OX,bb.GetRight()/1e6-OX;y1,y0=OY-bb.GetTop()/1e6,OY-bb.GetBottom()/1e6
    r=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
    for l in (['F.Cu','In1.Cu','In2.Cu','In3.Cu','In4.Cu','B.Cu'] if DB else ['F.Cu','In1.Cu','In2.Cu','B.Cu']):zone(b,b.FindNet('GND'),l,r,0,name=l+' GND')
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
