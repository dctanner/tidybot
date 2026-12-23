"""Branch guide: step geometry, document headings and installation offsets in mm."""
from textcad_catalog import OPTIONAL
from guide_data import GUIDE

ARM=['Upper_arm_SO101','Under_arm_SO101','Motor_holder_SO101_Wrist','Wrist_Roll_Pitch_SO101',
     'Wrist_Roll_Follower_SO101','Moving_Jaw_SO101']
ARM_SERVOS=['hw_arm_servo_'+j for j in ('shoulder','upper_arm','lower_arm','wrist','gripper')]
MOUNTS=['wheel_mount_left','wheel_mount_right']
HUBS=['hw_wheel_left','hw_wheel_right']
HUB_SCREWS=['hw_hub_screws_left','hw_hub_screws_right']
WHEEL_LEADS=['hw_lead_left','hw_lead_right']
WHEELS=HUBS+HUB_SCREWS+['hw_bolts_wheel','hw_wheel_nuts']+WHEEL_LEADS
PI_BASE=['hw_pi5','hw_cooler','hw_pi_screw','hw_brass_lower','hw_pi_power']
HATS=['hw_hat','hw_brass_upper','hw_ddsm_hat']
PI=PI_BASE+HATS
HOLDER=['hw_washer','camera_base','hw_stack_screw','hw_tower_screw']
CAMERA=['hw_gemini','hw_camera_screws','hw_gemini_usb']
CASTERS=['hw_caster_support','hw_caster_seats','hw_bolts_caster']
LEADS=['hw_usb_plugs','lead_usb_hat','lead_servo_arm','lead_ddsm']
PANELS=['hw_ups_shield','hw_ups_frame1','hw_ups_frame2']
MODULE=PANELS+['hw_ups','hw_ups_fix']
TRAY=['ups_adapter']+MODULE
UPS=TRAY+['hw_ups_anchor','hw_guard_screws','hw_cells','hw_guard']
CONTROLS=['hw_button','hw_barrel']
OPEN=['chassis']+PI+HOLDER+CAMERA+CASTERS+MOUNTS+WHEELS+UPS+LEADS+ARM+ARM_SERVOS
ASSEMBLY=GUIDE+'/Assembly.md'
PRINTING=GUIDE+'/Printing.md'
POWER=GUIDE+'/Power.md'
WRIST_DOC='docs/WRIST_CAMERA.md'
STEPS=[
 ('Print the custom parts',PRINTING,'Custom parts',[],'custom'),
 ('Print the official SO-101 arm parts',PRINTING,'Official SO-101 parts',ARM,'preview'),
 ('Print the compact wrist camera mount',WRIST_DOC,'Printing the mount',[OPTIONAL],'reference'),
 ('Check the parts, power isolated',ASSEMBLY,'Dry fit',['chassis']+PI+HOLDER,'bench'),
 ('Check the UPS isolation hold',POWER,'Power hold',PANELS+['hw_ups','hw_guard','hw_hat','hw_ddsm_hat']+CONTROLS,'preview'),
 ('Fit the acrylic stack and M2.5 screws',ASSEMBLY,'Bench carrier',TRAY,'bench'),
 ('Identify ports and leads',ASSEMBLY,'Ports and leads',PI+LEADS,'preview'),
 ('Mount the Pi before the caster',ASSEMBLY,'Pi and chassis',['chassis']+PI_BASE,'add'),
 ('Fit the front support caster',ASSEMBLY,'Front caster',CASTERS,'add'),
 ('Keyed wheel mounts and pigtails',ASSEMBLY,'Wheel mounts',MOUNTS+WHEELS,'add'),
 ('Secure the stack and tower anchor',ASSEMBLY,'Stack and tower',ARM_SERVOS[:1]+HATS+HOLDER,'add'),
 ('Mount the Gemini and connect USB',ASSEMBLY,'Gemini and USB',CAMERA+LEADS,'add'),
 ('Secure the low UPS carrier',ASSEMBLY,'Carrier installation',UPS,'add'),
 ('Lower the shell and check rear controls',ASSEMBLY,'Shell and rear controls',['body_shell']+CONTROLS,'add'),
 ('Clip on the Gemini surround',ASSEMBLY,'Front surround',['camera_house'],'add'),
 ('Official arm',ASSEMBLY,'Arm',ARM+ARM_SERVOS[1:],'add'),
 ('Fit the Waveshare IMX335-B to the wrist mount',WRIST_DOC,'Fitting the camera',[OPTIONAL],'reference'),
 ('Review the assembly, unpowered',ASSEMBLY,'Review',[],'final'),
]
SUBSTEPS={
 5:[('**Insulation:**',PANELS+['hw_ups','hw_guard'],30),('**Rear controls:**',CONTROLS,15),('**Power rails:**',['hw_hat','hw_ddsm_hat'])],
 6:[('**Base panels:**',['ups_adapter']+PANELS,40),('**Bench screws:**',['ups_adapter','hw_ups_shield','hw_ups_fix'],30),('**Clearances:**',TRAY,35)],
 8:[('**Bottom screws:**',['chassis']+PI_BASE),('**Access check:**',['chassis','hw_pi_screw','hw_caster_support']),
    ('**Pi USB-C:**',['chassis','hw_pi5','hw_pi_power'],38)],
 9:[('**Support:**',['chassis']+CASTERS),('**Metal seats:**',CASTERS)],
 10:[('**Check the keys:**',MOUNTS),('**Socket access:**',['chassis']+MOUNTS+['hw_bolts_wheel','hw_wheel_nuts']),
     ('**Seat each hub:**',MOUNTS+HUBS+HUB_SCREWS),('**Route the lead:**',MOUNTS+HUBS+WHEEL_LEADS),
     ('**Bolt to the floor:**',['chassis']+MOUNTS+WHEELS),('**Check before power:**',MOUNTS+WHEELS),
     ('**Stiffening walls:**',['chassis']+MOUNTS+WHEEL_LEADS,28)],
 11:[('**Shoulder:**',['chassis',ARM_SERVOS[0]]),('**Board stack:**',PI),
     ('**Holder:**',PI+HOLDER[:3],130),('**Tower anchor:**',['chassis','camera_base','hw_tower_screw',ARM_SERVOS[0]]+PI+['hw_stack_screw'],169)],
 12:[('**Camera:**',HOLDER+CAMERA[:2],35),('**USB drop:**',['camera_base']+CAMERA,320),('**Other leads:**',PI+LEADS)],
 13:[('**Engage:**',['chassis']+TRAY,35),('**UPS anchor:**',['chassis','ups_adapter','hw_ups_anchor','hw_ups']+PANELS,6),
     ('**Rear posts:**',['chassis','ups_adapter','hw_guard_screws']+WHEEL_LEADS,28),('**Wire guards:**',['ups_adapter']+MOUNTS+HUBS+WHEEL_LEADS+['hw_guard_screws'],36),
     ('**Cells and cover:**',['chassis']+UPS,30),('**Removal:**',['chassis']+UPS+HUBS,45)],
 14:[('**Vertical drop:**',['body_shell','camera_base']+CAMERA,220),
     ('**Rear clips:**',['body_shell','chassis'],18),('**Side clips:**',['body_shell','chassis'],110),
     ('**Panel holes:**',['body_shell'],0),('**Rear controls:**',['body_shell']+CONTROLS,10)],
 15:[('**Clip guides:**',['camera_base','camera_house'],230),('**Fit last:**',['body_shell','camera_house','camera_base']+CAMERA,215)],
 18:[('**Shell off:**',OPEN,235),('**Battery side:**',OPEN,45),
     ('**Backplate:**',['camera_base','camera_house']+CAMERA,35)],
}
REAR_VIEW={5,6,12,13,14}
ARM_NOTE=16
BOM_USE=[
 ('Raspberry Pi 5',[4,7,8,11,18]),('Active Cooler',[4,8]),('microSD',[7]),
 ('Waveshare IMX335',[17,18]),('IMX335-B supplied',[12,17]),('Orbbec Gemini',[12,14,15,18]),
 ('Right-angle USB-C',[12,14,15,18]),('Short USB-A',[4,7,12]),('Externally powered',[18]),
 ('Feetech STS3215',[7,11,12,16]),('Waveshare DDSM210',[7,10,12]),
 ('Waveshare Bus Servo Driver',[4,5,7,11]),('Waveshare DDSM Driver',[4,5,7,11]),
 ('Waveshare UPS Module',[5,6,13,14]),('18650 dummy',[5,13]),
 ('UPS latching push-button',[5,14]),('UPS DC5521 barrel jack',[5,14]),('Caster #2692',[9]),('PETG chalk',[1,2,3])]
POWER_ITEMS=('Waveshare UPS Module','18650 dummy','UPS latching push-button','UPS DC5521 barrel jack','Waveshare Bus Servo Driver','Waveshare DDSM Driver')
HARDWARE_USE={
 'F-HUB':[10],'F-M3x12':[10],'F-M3-LOCK':[10],'F-M3x6':[12,17],
 'F-K30':[9,11,13],'F-SEAT':[9],'F-UPS-M25':[6,13],
 'F-M25x6':[4,8,11],'F-PI-POST':[4,8],'F-HAT-POST':[4,11],'F-SHIM':[4,11],
 'F-PI-HAT':[4,11],'F-WRIST-M2':[17],'F-SERVO':[7,11,16]}


def explode(name):
    if name in ARM:return [0,0,90]
    if name.startswith('wheel_'):return [-45 if 'left' in name else 45,0,0]
    if name=='camera_house':return [0,-62,0]
    if name=='camera_base':return [0,-4,55]
    if name=='body_shell':return [0,0,125]
    return [0,0,45]


def motion(i,nodes):
    """Assembly order for the branch-specific interfaces, not a motion plan."""
    if i==6:
        nodes['ups_adapter'].pop('k')
        for j,name in enumerate(MODULE):
            offset=nodes[name]['k'][0][1]
            nodes[name]['k']=[[j*.36,offset],[j*.36+.86,[0,0,0]]]
    if i==8:
        nodes['chassis'].pop('k')
        nodes['hw_pi_power']['k']=[[1.75,[0,7,0]],[2.4,[0,0,0]]]
    if i==10:
        # Hub, bracket and dressed lead enter as one bench assembly.
        for j,sign in enumerate((-1,1)):
            for group in (MOUNTS,HUBS,HUB_SCREWS,WHEEL_LEADS):
                nodes[group[j]]['k']=[[0,[sign*45,0,0]],[1.25,[0,0,0]]]
        nodes['hw_bolts_wheel']['k']=[[1.35,[0,0,-22]],[2.15,[0,0,0]]]
        nodes['hw_wheel_nuts']['k']=[[2.25,[0,0,36]],[3.15,[0,0,0]]]
    if i==11:
        nodes['camera_base']['k']=[[1,[0,-4,55]],[1.85,[0,-4,8]],[2.15,[0,0,8]],[2.45,[0,0,0]]]
        nodes['hw_stack_screw']['k']=[[2.5,[0,0,40]],[3.25,[0,0,0]]]
        nodes['hw_tower_screw']['k']=[[3.3,[0,-36,0]],[4.05,[0,0,0]]]
    if i==12:
        nodes['hw_gemini']['k']=[[0,[0,0,35]],[.95,[0,0,0]]]
        nodes['hw_camera_screws']['k']=[[1,[0,12,0]],[1.6,[0,0,0]]]
        nodes['hw_gemini_usb']['k']=[[1.65,[-22,0,0]],[2.35,[0,0,0]]]
    if i==13:
        # Keep the four underside screws in the bench assembly. Insert
        # the horizontal screw through empty bays before the cells and lid.
        for name in TRAY:
            nodes[name]['k']=[[0,[0,4,62]],[1.2,[0,4,0]],[1.8,[0,0,0]]]
        nodes['hw_ups_anchor']['k']=[[1.9,[0,74,0]],[3.1,[0,0,0]]]
        nodes['hw_guard_screws']['k']=[[3.2,[0,0,48]],[4,[0,0,0]]]
        nodes['hw_cells']['k']=[[4.1,[0,0,62]],[5.1,[0,0,0]]]
        nodes['hw_guard']['k']=[[5.2,[0,0,74]],[6.1,[0,0,0]]]
    if i==14:
        nodes['body_shell']['k']=[[0,[0,0,125]],[1.65,[0,0,0]]]
        nodes['hw_button']['k']=[[1.75,[0,45,0]],[2.55,[0,0,0]]]
        nodes['hw_barrel']['k']=[[2.6,[0,45,0]],[3.4,[0,0,0]]]
    if i==15:nodes['camera_house']['k']=[[0,[0,-62,0]],[1.8,[0,0,0]]]
    return max((v['k'][-1][0] for v in nodes.values() if 'k' in v),default=0)
