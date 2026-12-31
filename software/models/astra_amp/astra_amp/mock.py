"""Offline integration inputs, never included in live prompts or fallbacks."""

HOVER = """
o=scene.object(target_id)
x=o['low'][0]-.005
z=o['high'][2]
y=(o['low'][1]+o['high'][1])/2
pose=robot.ik(x,z+.035,np.pi/2,0)
if not pose.feasible or abs(y)>.005:
    plan.finish('unreachable_from_here')
else:
    notebook.update(x=min(x,.198-.015),z=z)
    plan.waypoint(pose.q,1.)
    plan.reobserve('wrist')
"""
GRASP = """
x=scene.object(target_id)['low'][0]-.005
z=notebook['z']
plan.waypoint(robot.ik(x,z/2+.003,np.pi/2,0).q,1.)
plan.aperture(.012)
plan.waypoint(robot.ik(notebook['x'],z+.036,np.pi/2,0).q,1.)
plan.reobserve('wrist')
"""
HOLD = """
if .026<scene.jaws()['width']<.034:
    plan.waypoint(robot.ik(notebook['x'],notebook['z']+.036,np.pi/2,0).q,2.1)
    plan.reobserve('wrist')
else:
    plan.finish('no_grip')
"""
DEPOSIT = """
x=.131-.015
plan.waypoint(robot.ik(x,.066,np.pi/2,0).q,1.2)
plan.waypoint(robot.ik(x,.016,np.pi/2,0).q,1.)
plan.aperture(.05)
plan.waypoint(robot.ik(x-.005,.065,np.pi/2,0).q,1.)
plan.reobserve('front')
"""


class Mock:
    model = "mock-v1"

    def __init__(self, demo):
        self.tray = demo == "tray"
        programs = [HOVER]
        if demo != "hover":
            programs.append(GRASP if demo != "retain" else RETAIN)
            if demo != "retain":
                programs.append(HOLD)
            if demo == "turn":
                programs.append("plan.reposition(0,.35); plan.reobserve('front')")
            elif demo != "retain":
                programs.append(TRAY if self.tray else DEPOSIT)
        self.programs = iter(programs)

    def ask(self, snapshot, history, remaining):
        if self.tray and len(history) >= 3 and snapshot.dock[0] > 0.180:
            return "run_program", {
                "source": "plan.reposition(min(.04,scene.dock()[0]-.167),0);plan.reobserve('front')"
            }
        source = next(self.programs, None)
        if not source:
            return "report_complete", {"reason": "end of mock inputs"}
        return "run_program", {"source": source}


RETAIN = """
o=scene.object(target_id)
x=o['low'][0]-.0035
h=o['high'][2]
for z,t in [(.037,.65),(max(.0148,h/2+.0039),.7)]:
    plan.waypoint(robot.ik(x,z,np.pi/2,0).q,t)
plan.aperture(.020)
plan.waypoint(robot.ik(notebook['x'],.063,np.pi/2,0).q,1.1)
plan.reobserve('wrist')
"""

TRAY = """
x=scene.dock()[0]-.015
plan.waypoint(robot.ik(x,.064,np.pi/2,0).q,1.2)
plan.waypoint(robot.ik(x,.0198,np.pi/2,0).q,1.)
plan.aperture(.043)
plan.waypoint(robot.ik(x-.003,.065,np.pi/2,0).q,1.)
plan.reobserve('front')
"""
