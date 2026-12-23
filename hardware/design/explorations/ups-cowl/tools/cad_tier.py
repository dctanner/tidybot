"""Upper-tier hardware and local cable gauges for the 15 mm stack study."""
from service_params import (UPPER_GAP,DROP,STACK_SHIFT,DDSM_FACE,SERVO_TOP,
                            ORIGINAL_HOLES,PI_POWER,STACK_POSE,STACK_TURN,box,cyl,move,xf)
from cad_pi5 import stack_transforms as original_transforms
from cad_hat_mount import hardware,standoff
from cad_ddsm_hat import lead_allocations


def board_poses():
    return {name:STACK_POSE@move(z=-DROP if name=='ddsm_hat' else 0.)@pose
            for name,pose in original_transforms().items()}


def stack_fasteners():
    # Rebuild, don't scale: the M2.5 stud and socket depths are unchanged.
    pieces=hardware();del pieces['tower_screw']
    for i,(x,y) in enumerate(ORIGINAL_HOLES,1):
        pieces[f'brass_upper_{i}']=standoff(x,y,SERVO_TOP,UPPER_GAP,female_both_ends=False)
    return {name:xf(s,STACK_POSE@move(z=-DROP if name.startswith(('washer_', 'stack_screw_')) else 0.))
            for name,s in pieces.items()}


def cable_gauges():
    """First turns, not qualified plugs. In installed robot coordinates.

    The old 16 mm drops cross the lower board. Route the UART leads sideways
    over M1, and take the lower power lead outboard instead of into DC1.
    """
    groups={k:[q.translate((0,STACK_SHIFT,-DROP if k.startswith('DDSM ') else 0.)) for q in qs]
            for k,qs in lead_allocations().items()}
    d,s=DDSM_FACE,SERVO_TOP
    groups['DDSM P3 TTL'][1:]=[box(-65,-50,-36.5,-32.5,d-12,d-8)]
    groups['DDSM P4 TTL'][1:]=[box(-48,-43.1,-42.8,-36.,d-12,d-8),
                                box(-65,-43.1,-42.8,-38.8,d-12,d-8)]
    groups['servo H2 arm']=[box(-55,-43,-53.7,-47.1,s+5.9,s+12.),
                            box(-72,-52,-51.6,-48.,s+8.2,s+12.)]
    groups['servo XT60'][1]=box(24.,43.,-56.,-50.,s+4.35,s+9.35)
    groups['servo Type_C1'][0]=box(10.65,29.,-41.6,-30.8,s-1.3,s+3.6)
    placed={k:[xf(q,STACK_TURN) for q in qs] for k,qs in groups.items()}
    # Illustrative lead only. The socket and boot follow the Pi; the
    # inboard end of the free lead stays beside the stationary tower.
    x,y,z=PI_POWER
    tower_side=25.3
    placed['Pi USB-C power']=[box(x-6,x+6,y,y+13,z-3.5,z+3.5),
                              cyl(2.25,x-5.-tower_side,'x',(tower_side,y+8.,z))]
    return placed
