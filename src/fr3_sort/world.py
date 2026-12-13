#!/usr/bin/python3
import random
import sys
from pathlib import Path

rng = random.Random(int(sys.argv[1]))
models = []


def box(name, x, y, z, a, b, c, color, movable=False, yaw=0,cylinder=False):
    shape = f'<geometry><box><size>{a} {b} {c}</size></box></geometry>'
    if cylinder:
        shape=f'<geometry><cylinder><radius>{a/2}</radius><length>{c}</length></cylinder></geometry>'
    sensor = "" if name.startswith("block") else f'<sensor name="touch" type="contact"><topic>/touch/{name}</topic><contact><collision>solid</collision></contact></sensor>'
    models.append(f"""<model name="{name}"><static>{int(not movable)}</static>
    <pose>{x} {y} {z} 0 0 {yaw}</pose><link name="body">
    <inertial><mass>0.04</mass><inertia><ixx>0.00001</ixx><iyy>0.00001</iyy><izz>0.00001</izz></inertia></inertial>
    <collision name="solid">{shape}</collision><visual name="surface">{shape}
    <material><ambient>{color} 1</ambient><diffuse>{color} 1</diffuse></material></visual>{sensor}
    </link></model>""")


import os
from math import pi

steel='0.48 0.52 0.56'
graphite='0.065 0.085 0.11'
silver='0.68 0.72 0.75'
amber='1 0.55 0.035'
white='0.96 0.98 1'
colors=['0.93 0.017 0.012','0.01 0.78 0.065','0.015 0.085 0.99']
parts=[]


def part(x,y,z,a,b,c,color,solid=True,radius=None):
    shape=(f'<cylinder><radius>{radius}</radius><length>{c}</length></cylinder>'
           if radius else f'<box><size>{a} {b} {c}</size></box>')
    ident=f'p{len(parts)}'
    body=f'<pose>{x} {y} {z} 0 0 0</pose><geometry>{shape}</geometry>'
    if solid:
        parts.append(f'<collision name="{ident}">{body}</collision>')
    parts.append(f'<visual name="{ident}">{body}<material><ambient>{color} 1</ambient><diffuse>{color} 1</diffuse><specular>0.18 0.19 0.20 1</specular></material></visual>')


# White stencil lettering on the horizontal flanges, facing the front of the cell.
glyphs={'R':[30,17,17,30,20,18,17],'E':[31,16,16,30,16,16,31],
        'D':[30,17,17,17,17,17,30],'G':[15,16,16,23,17,17,15],
        'N':[17,25,25,21,19,19,17],'B':[30,17,17,30,17,17,30],
        'L':[16,16,16,16,16,16,31],'U':[17,17,17,17,17,17,14],
        'I':[31,4,4,4,4,4,31]}
def label(word,x,y,z):
    part(x,y,z,.031,.14,.003,graphite,False)
    pitch=.00345
    for n,ch in enumerate(word):
        for r,row in enumerate(glyphs[ch]):
            for j in range(5):
                if row & (16>>j):
                    part(x+(r-3)*pitch,y+(6*n+j-3*len(word)+1)*pitch,z+.002,
                         pitch,pitch,.0006,white,False)


box('table',.3,0,-.04,1.2,1.25,.08,steel)
part(.3,0,-.855,14,14,.05,'0.24 0.28 0.32')
for sign in (-1,1):
    for end in (-.23,.83):
        part(end,sign*.56,-.43,.066,.066,.74,silver)
        part(end,sign*.56,-.79,.085,.085,.08,graphite)
        part(end+.033,sign*.56,-.42,.002,.009,.67,graphite,False)
    part(.30,sign*.56,-.13,1.11,.06,.09,graphite)
    part(.30,sign*.56,-.66,1.11,.045,.05,steel)
part(.83,0,-.13,.06,1.13,.09,graphite)
part(.899,0,-.064,.004,1.245,.016,graphite,False)
part(.902,0,-.061,.003,1.20,.004,amber,False)
# Flush mounting plate. The world-fixed base stays at z=0.
part(0,0,-.004,.27,.28,.009,graphite,False)
for x in (-.112,.112):
    for y in (-.114,.114):
        part(x,y,.003,0,0,.006,silver,True,.009)
part(.46,-.218,.00025,.38,.356,.0005,'0.23 0.27 0.30',False)
for x in (.27,.65):
    part(x,-.218,.009,.008,.368,.018,graphite)
for y in (-.40,-.036):
    part(.46,y,.009,.38,.008,.018,graphite)
label('IN',.683,-.218,.002)
# Cantilever and camera enclosures, outside sensor frusta.
part(-.25,.55,.665,.055,.055,1.33,graphite)
part(.10,.55,1.333,.75,.045,.05,silver)
part(.45,.275,1.333,.045,.595,.05,silver)
part(.45,0,1.283,.066,.155,.058,graphite)
for y in (-.05,0,.05):
    part(.45,y,1.253,0,0,.005,'0.06 0.12 0.16',False,.014)
part(1.45,0,.19,.088,.112,.055,graphite)
part(1.46,0,-.31,.035,.035,.95,steel)
part(1.46,0,-.805,.17,.17,.05,graphite)
for i,color in enumerate(colors):
    height = rng.uniform(.036,.044)
    cylinder = i==int(sys.argv[1])%3
    width=rng.uniform(.035,.041) if cylinder else rng.uniform(.029,.036)
    length=width if cylinder else rng.uniform(.045,.053)
    if os.getenv('CUBE')=='1' and i==(int(sys.argv[1])+1)%3:
        length=width=height
    box(f'block{i}',rng.uniform(.376,.55),-.295+i*.095+rng.uniform(-.012,.012),
        height/2+.002,length,width,height,color,True,rng.uniform(-pi/2,pi/2),cylinder)
    x,y=.205+.18*i,.365
    box(f'bin{i}',x,y,.005,.16,.16,.01,graphite)
    for sign in (-1,1):
        box(f'x{i}_{sign}',x+sign*.075,y,.04,.01,.16,.08,color)
        box(f'y{i}_{sign}',x,y+sign*.075,.04,.14,.01,.08,color)
    label(['RED','GREEN','BLUE'][i],x+.058,y,.0815)
box('obstacle',rng.uniform(.34,.49),rng.uniform(-.548,-.525),.08,.07,.07,.16,'0.98 0.01 0.8',True)
models[-1]=models[-1].replace('</model>', '<plugin filename="gz-sim-velocity-control-system" name="gz::sim::systems::VelocityControl"/></model>')
# Expansion joints, inset perimeter marking and brushed extrusion details.
for tile in range(-6,7):
    part(tile*.85,0,-.829, .004,11,.001,'0.15 0.18 0.21',False)
    part(0,tile*.85,-.829,11,.004,.001,'0.15 0.18 0.21',False)
for sign in (-1,1):
    part(.3,sign*.95,-.827,2.05,.032,.002,amber,False)
    part(.3+sign*1.01,0,-.827,.032,1.90,.002,amber,False)
    part(.3,sign*.60,.0006,1.16,.012,.001,graphite,False)
    for x in (-.26,.86):
        part(x,sign*.60,.002,0,0,.003,silver,False,.005)
    part(-.25+.028, .55+sign*.014,.665,.002,.004,1.30,steel,False)
part(-.25,.55,.015,.10,.10,.03,graphite)
part(-.25,.55,.05,.065,.065,.016,amber,False)
for sign in (-1,1):
    part(.46,-.218+sign*.155,.0008,.345,.002,.0006,silver,False)
    part(.46+sign*.172,-.218,.0008,.002,.31,.0006,silver,False)
part(.385,.365,.0004,.55,.19,.0008,graphite,False)
for y in (.273,.457):
    part(.385,y,.001,.55,.003,.001,amber,False)
for x in (-.045,.045):
    part(x,.124,.002,.035,.004,.002,amber,False)
# Narrow bands follow the moving body. The tracked magenta top remains exposed.
for j,zband in enumerate((-.058,-.041,.038,.055)):
    band=graphite if j%2 else amber
    stripe=f'<visual name="stripe{j}"><pose>0 0 {zband} 0 0 0</pose><geometry><box><size>.071 .071 .017</size></box></geometry><material><ambient>{band} 1</ambient><diffuse>{band} 1</diffuse></material></visual>'
    models[-1]=models[-1].replace('</link>',stripe+'</link>')
import re
parts.append('<sensor name="touch" type="contact"><contact>'+''.join(
    f'<collision>{cid}</collision>' for cid in re.findall(r'<collision name="(p[0-9]+)"',''.join(parts)))+'</contact></sensor>')
for i in range(12):
    part(.285+i*.033,-.45,.001,.019,.01,.002,amber if i%2 else graphite,False)
models.append('<model name="workstation"><static>true</static><link name="frame">'+''.join(parts)+'</link></model>')
Path('build/cell.sdf').write_text("""<sdf version="1.9"><world name="cell">
<plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>
<plugin filename="gz-sim-contact-system" name="gz::sim::systems::Contact"/>
<plugin filename="gz-sim-user-commands-system" name="gz::sim::systems::UserCommands"/>
<plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>
<plugin filename="gz-sim-sensors-system" name="gz::sim::systems::Sensors"><render_engine>ogre2</render_engine></plugin>
<scene><ambient>0.55 0.57 0.61 1</ambient><background>0.19 0.23 0.28 1</background><shadows>true</shadows></scene>
<light name="key" type="directional"><pose>2 -2 4 0 0 0</pose><cast_shadows>true</cast_shadows><diffuse>0.72 0.71 0.67 1</diffuse><specular>0.32 0.32 0.32 1</specular><direction>-0.45 0.38 -1</direction></light>
<light name="fill" type="directional"><cast_shadows>false</cast_shadows><diffuse>0.3 0.34 0.4 1</diffuse><direction>0.4 -0.8 -0.6</direction></light>
<model name="presentation"><static>true</static><pose>2.05 -0.41 1.39 0 0.555 2.91</pose>
<link name="mount"><sensor name="overview" type="camera"><topic>/overview</topic>
<update_rate>15</update_rate><always_on>true</always_on>
<camera><horizontal_fov>1.015</horizontal_fov><image><width>1280</width><height>800</height></image>
<clip><near>0.05</near><far>30</far></clip></camera></sensor></link></model>

<model name="side"><static>true</static><pose>1.40 0 0.19 0 0 3.14159265359</pose>
<link name="mount"><sensor name="side" type="camera"><topic>/side</topic>
<update_rate>12</update_rate><always_on>true</always_on>
<camera><horizontal_fov>1.35</horizontal_fov><image><width>640</width><height>480</height></image>
<clip><near>0.08</near><far>2</far></clip></camera></sensor></link></model>
<model name="overhead"><static>true</static><pose>0.45 0 1.25 0 1.57079632679 0</pose>
<link name="mount"><sensor name="rgbd" type="rgbd_camera"><topic>/overhead</topic>
<gz_frame_id>optical</gz_frame_id><update_rate>8</update_rate><always_on>true</always_on>
<camera><horizontal_fov>1.08</horizontal_fov><image><width>640</width><height>480</height></image>
<clip><near>0.08</near><far>2</far></clip></camera></sensor></link></model>
""" + ''.join(models) + '</world></sdf>')
