"""Branch-only wheel lead pose. Purchased parts are never modified."""
from functools import lru_cache
from service_params import *
from cad_wheels import BEND_R, JACKET_R, robot_from_vendor
from cad_wheels import dressed_lead as upright_lead, purchased_wheel as vendor_wheel


@lru_cache(None)
def dressed_lead(side):
    # Preserve the original straight vendor fanout. Allow another 3 mm
    # straight to escape the slot, then dress the R14 bend towards the tail.
    sign=1 if side=='right' else -1
    source=(robot_from_vendor(side)@[4.775,23.25,8.27,1])[:3]
    inward=np.array([-sign,0.,0.])
    theta=math.radians(LEAD_RAKE)
    axis=np.array([0.,math.sin(theta),math.cos(theta)])
    start=source+inward*LEAD_RUN
    end=start+BEND_R*(inward+axis)
    path=b.Edge.make_tangent_arc(start,inward,end)
    plane=b.Plane(origin=start,x_dir=(0,1,0),z_dir=inward)
    section=(plane*b.SlotOverall(JACKET_R*2,4.)).face()
    bend=b.Solid.sweep(section,path)+b.Solid.extrude(section,tuple(source-start))
    straight=35.-LEAD_RUN-math.pi*BEND_R/2
    stem=b.Solid.make_cylinder(JACKET_R,straight,b.Plane(origin=end,z_dir=axis))
    return b.Compound(children=[bend+stem,placed_plug(side,upright_lead(side).solids()[1])])


def placed_plug(side,plug):
    # Transform the unchanged rigid plug or its authored display gauge.
    sign=1 if side=='right' else -1
    source=(robot_from_vendor(side)@[4.775,23.25,8.27,1])[:3]
    shifted=plug.translate((-sign*LEAD_RUN,0,-LEAD_RUN))
    return shifted.rotate(b.Axis(source,(1,0,0)),-LEAD_RAKE)


def lead_display(side):
    """Analytic sweep and an authored box, not the purchased plug mesh."""
    lo,hi=(30.84,35.36) if side=='right' else (-35.36,-30.84)
    return (dressed_lead(side).solids()[0],
            placed_plug(side,box(lo,hi,29.1,38.9,52.71,59.61)))


@lru_cache(None)
def purchased_wheel(side,group):
    if group!='stationary':raise ValueError('Stationary wheel only')
    # The stock compound places the intact hub bodies before its lead.
    return b.Compound(children=[*vendor_wheel(side,'stationary').solids()[:-2],dressed_lead(side)])
