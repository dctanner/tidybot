"""Branch guide: step geometry, document headings and installation offsets in mm."""
from textcad_catalog import OPTIONAL
from guide_data import GUIDE

ARM=['Upper_arm_SO101','Under_arm_SO101','Motor_holder_SO101_Wrist','Wrist_Roll_Pitch_SO101',
     'Wrist_Roll_Follower_SO101','Moving_Jaw_SO101']
ARM_SERVOS=['hw_arm_servo_'+j for j in ('shoulder','upper_arm','lower_arm','wrist','gripper')]
MOUNTS=['wheel_mount_left','wheel_mount_right']
HUBS=['hw_wheel_left','hw_wheel_right']
HUB_SCREWS=['hw_hub_screws_left','hw_hub_screws_right']
WHEELS=HUBS+HUB_SCREWS+['hw_bolts_wheel']
PI_BASE=['hw_pi5','hw_cooler','hw_pi_screw','hw_brass_lower']
HATS=['hw_hat','hw_brass_upper','hw_ddsm_hat']
PI=PI_BASE+HATS
HOLDER=['hw_washer','camera_base','hw_stack_screw','hw_tower_screw']
CAMERA=['hw_gemini','hw_camera_screws','hw_gemini_usb']
CASTERS=['hw_caster_support','hw_caster_seats','hw_bolts_caster']
LEADS=['hw_usb_plugs','lead_usb_hat','lead_servo_arm','lead_ddsm']
MODULE=['hw_ups','hw_ups_fix','hw_cells','hw_guard']
TRAY=['ups_adapter']+MODULE
UPS=TRAY+['hw_ups_screws']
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
 ('Check the UPS isolation hold',POWER,'Power hold',['hw_ups','hw_guard','hw_button','hw_hat','hw_ddsm_hat'],'preview'),
 ('Prepare the UPS carrier on the bench',ASSEMBLY,'Bench carrier',TRAY,'bench'),
 ('Identify ports and leads',ASSEMBLY,'Ports and leads',PI+LEADS,'preview'),
 ('Mount the Pi before the caster',ASSEMBLY,'Pi and chassis',['chassis']+PI_BASE,'add'),
 ('Fit the front support caster',ASSEMBLY,'Front caster',CASTERS,'add'),
 ('Keyed wheel mounts and pigtails',ASSEMBLY,'Wheel mounts',MOUNTS+WHEELS,'add'),
 ('Secure the stack and tower anchor',ASSEMBLY,'Stack and tower',ARM_SERVOS[:1]+HATS+HOLDER,'add'),
 ('Mount the Gemini and connect USB',ASSEMBLY,'Gemini and USB',CAMERA+LEADS,'add'),
 ('Slide in the UPS carrier',ASSEMBLY,'Carrier installation',UPS,'add'),
 ('Lower the shell, then fit the rocker',ASSEMBLY,'Shell and rocker',['body_shell','hw_button'],'add'),
 ('Clip on the Gemini surround',ASSEMBLY,'Front surround',['camera_house'],'add'),
 ('Official arm',ASSEMBLY,'Arm',ARM+ARM_SERVOS[1:],'add'),
 ('Fit the Waveshare IMX335-B to the wrist mount',WRIST_DOC,'Fitting the camera',[OPTIONAL],'reference'),
 ('Review the assembly, unpowered',ASSEMBLY,'Review',[],'final'),
]
SUBSTEPS={
 5:[('**Insulation:**',['hw_ups','hw_guard'],30),('**Switch:**',['hw_button'],30),('**Power rails:**',['hw_hat','hw_ddsm_hat'])],
 6:[('**Pads:**',['ups_adapter','hw_ups'],40),('**Bench screws:**',['ups_adapter','hw_ups','hw_ups_fix'],30),('**Clearances:**',TRAY,35)],
 8:[('**Bottom screws:**',['chassis']+PI_BASE),('**Access check:**',['chassis','hw_pi_screw','hw_caster_support'])],
 9:[('**Support:**',['chassis']+CASTERS),('**Metal seats:**',CASTERS)],
 10:[('**Check the keys:**',MOUNTS),('**Load the locknuts:**',MOUNTS+['hw_bolts_wheel']),
     ('**Seat each hub:**',MOUNTS+HUBS+HUB_SCREWS),('**Route the lead:**',MOUNTS+HUBS),
     ('**Bolt to the floor:**',['chassis']+MOUNTS+WHEELS),('**Check before power:**',MOUNTS+WHEELS)],
 11:[('**Shoulder:**',['chassis',ARM_SERVOS[0]]),('**Board stack:**',PI),
     ('**Holder:**',PI+HOLDER[:3],130),('**Tower anchor:**',['chassis','camera_base','hw_tower_screw',ARM_SERVOS[0]]+PI+['hw_stack_screw'],68)],
 12:[('**Camera:**',HOLDER+CAMERA[:2],35),('**USB drop:**',['camera_base']+CAMERA,320),('**Other leads:**',PI+LEADS)],
 13:[('**Engage:**',['chassis']+UPS,35),('**Service screws:**',UPS,30),('**Removal:**',['chassis']+UPS+HUBS,45)],
 14:[('**Vertical drop:**',['body_shell','camera_base']+CAMERA,220),('**Rocker:**',['body_shell','hw_button'],30)],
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
 ('Waveshare UPS Module',[5,6,13,14]),('18650 dummy',[5,6,13]),
 ('Round DPST rocker',[5,14]),('Caster #2692',[9]),('PETG chalk',[1,2,3])]
POWER_ITEMS=('Waveshare UPS Module','18650 dummy','Round DPST rocker','Waveshare Bus Servo Driver','Waveshare DDSM Driver')
HARDWARE_USE={
 'F-HUB':[10],'F-M3x12':[10],'F-M3-LOCK':[10],'F-M3x6':[12,17],
 'F-K30':[9,11,13],'F-SEAT':[9],'F-M3x14':[6,13],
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
    if i==8:nodes['chassis'].pop('k')
    if i==11:
        nodes['camera_base']['k']=[[1,[0,-4,55]],[1.85,[0,-4,8]],[2.15,[0,0,8]],[2.45,[0,0,0]]]
        for name,t in [('hw_stack_screw',2.5),('hw_tower_screw',3.3)]:
            nodes[name]['k']=[[t,[0,0,40]],[t+.75,[0,0,0]]]
    if i==12:
        nodes['hw_camera_screws']['k']=[[1,[0,12,0]],[1.6,[0,0,0]]]
        nodes['hw_gemini_usb']['k']=[[1.65,[-22,0,0]],[2.35,[0,0,0]]]
    if i==13:
        for name in TRAY:nodes[name]['k']=[[0,[0,9,62]],[1.1,[0,9,0]],[1.65,[0,0,0]]]
        nodes['hw_ups_screws']['k']=[[1.7,[0,0,40]],[2.55,[0,0,0]]]
    if i==14:
        nodes['body_shell']['k']=[[0,[0,0,125]],[1.65,[0,0,0]]]
        nodes['hw_button']['k']=[[1.75,[0,45,0]],[2.55,[0,0,0]]]
    if i==15:nodes['camera_house']['k']=[[0,[0,-62,0]],[1.8,[0,0,0]]]
    return max((v['k'][-1][0] for v in nodes.values() if 'k' in v),default=0)
