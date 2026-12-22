"""UPS Module 3S rear controls. Authored display and clearance gauges only.

Only the two shell bore sizes are specified. Do not machine the accessories
from these envelopes or infer the connector, thread or nut sizes from them.
"""
from service_params import BUTTON,BARREL,TAIL,WALL,cyl


def keepouts():
    """Allow for the body, retainer and start of the lead below the UPS."""
    def space(port,r,depth):
        x,z,_=port
        return cyl(r,depth,'y',(x,TAIL-WALL-depth-.1,z))
    return {'UPS button reserve':space(BUTTON,9.,40.),
            'DC jack reserve':space(BARREL,6.5,12.)+space(BARREL,5.,31.)}


def visual(name):
    """The two wired accessories shown without loose wires or hardware."""
    x,z,d=BUTTON if name=='button' else BARREL
    def drum(r,y0,y1):return cyl(r,y1-y0,'y',(x,TAIL+y0,z))
    if name=='button':
        yield 'Button barrel','metal',drum(d/2-.10,-17.,0.)
        yield 'Button bezel','metal',drum(7.1,0.,1.6)-drum(5.5,-.1,1.8)
        yield 'Push cap','dark',drum(5.35,0.,2.35)
    else:
        yield 'DC5521 jack','dark',(drum(d/2-.1,-13.,0.)+drum(5.2,0.,2.8))-drum(2.8,-8.,3.)
        yield 'DC5521 pin','metal',drum(1.,-8.,2.)
