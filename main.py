#!/usr/bin/env python3
"""The Cat Clearly Did Not Knock Over That Mug.

Deterministic pure-stdlib cartoon renderer: shapes drawn into a
2048x2048 buffer, box-downscaled, written as 1024x1024 PNG to
/output/entry.png (or output/entry.png beside this file locally).
No network, fonts, or packages.
"""
import math, os, struct, zlib

SCALE = 2
SIZE = 1024
W = H = SIZE * SCALE
pixels = bytearray(W * H * 3)

def paint_row(y, x0, x1, colour):
    if y < 0 or y >= H: return
    x0, x1 = max(0, x0), min(W - 1, x1)
    if x1 < x0: return
    s = (y * W + x0) * 3
    pixels[s:s + (x1 - x0 + 1) * 3] = bytes(colour) * (x1 - x0 + 1)

def rect(x, y, w, h, c):
    for yy in range(int(y * SCALE), int((y + h) * SCALE)):
        paint_row(yy, int(x * SCALE), int((x + w) * SCALE) - 1, c)

def ellipse(cx, cy, rx, ry, c, rot=0.0):
    cx, cy, rx, ry = cx*SCALE, cy*SCALE, rx*SCALE, ry*SCALE
    co, si = math.cos(rot), math.sin(rot)
    ey = math.sqrt((rx*si)**2 + (ry*co)**2)
    for yy in range(int(cy-ey), int(cy+ey)+1):
        dy = yy - cy
        a = (co/rx)**2 + (si/ry)**2
        b = 2*dy*co*si*(1/rx**2 - 1/ry**2)
        cc = (dy*si/rx)**2 + (dy*co/ry)**2 - 1
        disc = b*b - 4*a*cc
        if disc < 0: continue
        root = math.sqrt(disc)
        paint_row(yy, int(cx+(-b-root)/(2*a)), int(cx+(-b+root)/(2*a)), c)

def circle(cx, cy, r, c): ellipse(cx, cy, r, r, c)

def rounded_rect(x, y, w, h, r, c):
    rect(x+r, y, w-2*r, h, c); rect(x, y+r, w, h-2*r, c)
    for cx, cy in [(x+r,y+r),(x+w-r,y+r),(x+r,y+h-r),(x+w-r,y+h-r)]:
        circle(cx, cy, r, c)

def polygon(points, c):
    ys = [p[1] for p in points]
    for yy in range(int(min(ys)*SCALE), int(max(ys)*SCALE)+1):
        y = yy / SCALE; crossings = []
        for i in range(len(points)):
            x1,y1 = points[i]; x2,y2 = points[(i+1)%len(points)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                crossings.append(x1 + (y-y1)*(x2-x1)/(y2-y1))
        crossings.sort()
        for i in range(0, len(crossings)-1, 2):
            paint_row(yy, int(crossings[i]*SCALE), int(crossings[i+1]*SCALE), c)

def thick_line(x1,y1,x2,y2,width,c):
    steps = max(2, int(math.hypot(x2-x1,y2-y1)*2))
    for i in range(steps+1):
        t = i/steps
        circle(x1+(x2-x1)*t, y1+(y2-y1)*t, width/2, c)

def arc(cx,cy,r,a0,a1,width,c):
    steps = max(8, int(abs(a1-a0)*r/4))
    for i in range(steps+1):
        a = a0 + (a1-a0)*i/steps
        circle(cx+r*math.cos(a), cy+r*math.sin(a), width/2, c)

def ring(cx,cy,rx,ry,width,c,rot=0.0):
    for i in range(321):
        a = 2*math.pi*i/320
        x,y = rx*math.cos(a), ry*math.sin(a)
        circle(cx+x*math.cos(rot)-y*math.sin(rot),
               cy+x*math.sin(rot)+y*math.cos(rot), width/2, c)

def curve(points, width, c):
    pts = [points[0]] + list(points) + [points[-1]]
    for i in range(len(pts)-3):
        p0,p1,p2,p3 = pts[i:i+4]
        for j in range(41):
            t = j/40; t2,t3 = t*t,t*t*t
            x = 0.5*((2*p1[0])+(-p0[0]+p2[0])*t+(2*p0[0]-5*p1[0]+4*p2[0]-p3[0])*t2+(-p0[0]+3*p1[0]-3*p2[0]+p3[0])*t3)
            y = 0.5*((2*p1[1])+(-p0[1]+p2[1])*t+(2*p0[1]-5*p1[1]+4*p2[1]-p3[1])*t2+(-p0[1]+3*p1[1]-3*p2[1]+p3[1])*t3)
            circle(x,y,width/2,c)

def write_png():
    out = bytearray(SIZE*SIZE*3)
    for y in range(SIZE):
        for x in range(SIZE):
            i = (y*SIZE+x)*3
            for k in range(3):
                out[i+k] = (pixels[((2*y)*W+2*x)*3+k] + pixels[((2*y)*W+2*x+1)*3+k]
                            + pixels[((2*y+1)*W+2*x)*3+k] + pixels[((2*y+1)*W+2*x+1)*3+k])//4
    raw = b''.join(b'\x00'+bytes(out[y*SIZE*3:(y+1)*SIZE*3]) for y in range(SIZE))
    def chunk(tag,data):
        body = tag+data
        return struct.pack('>I',len(data))+body+struct.pack('>I',zlib.crc32(body)&0xffffffff)
    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', struct.pack('>IIBBBBB',SIZE,SIZE,8,2,0,0,0))
           + chunk(b'IDAT', zlib.compress(raw,6)) + chunk(b'IEND',b''))
    dest = '/output/entry.png' if os.path.isdir('/output') else os.path.join(
        os.path.dirname(os.path.abspath(__file__)),'output','entry.png')
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest,'wb') as f: f.write(png)
    print('wrote',dest,len(png),'bytes')

INK=(46,36,44); WALL=(250,228,196); WALL2=(244,214,172)
TABLE=(166,106,62); TABLE_D=(138,84,46); TABLE_L=(196,138,84)
GREY=(148,152,168); GREY_D=(112,116,136); GREY_L=(196,200,214)
CREAM=(252,244,230); PINK=(248,150,160); RED=(222,62,62)
RED_D=(182,40,48); COFFEE=(92,52,30); COFFEE_L=(140,88,50)
GOLD=(252,196,64); TEAL=(72,168,168); GREEN=(96,186,110)
WHITE=(255,255,255); BROWN=(110,70,42)

# Warm kitchen wall, window light, crooked picture (collateral damage).
rect(0,0,SIZE,SIZE,WALL)
for i in range(8): rect(0,i*128,SIZE,64,WALL2 if i%2 else WALL)
ellipse(330,330,420,360,(252,238,210))
# Window top-left with sun.
rounded_rect(52,52,252,300,18,BROWN)
rounded_rect(72,72,212,260,10,(178,226,244))
circle(140,150,42,GOLD)
ellipse(220,300,86,34,WHITE); ellipse(130,262,64,26,WHITE)
rect(170,72,14,260,BROWN); rect(72,196,212,14,BROWN)
# Crooked framed fish picture, top-right, tilted by the incident.
polygon([(700,66),(962,110),(938,300),(676,252)],BROWN)
polygon([(722,92),(938,128),(918,274),(700,236)],(240,248,240))
ellipse(820,182,74,34,TEAL,0.16)
polygon([(888,168),(934,140),(930,206)],TEAL)
circle(772,172,8,INK)
arc(820,196,44,0.3,2.6,6,(120,200,200))
# Shelf with jars; one jar wobbling at the edge.
rect(640,392,340,18,BROWN)
for x,c in [(676,RED),(748,GOLD),(820,TEAL)]:
    rounded_rect(x,312,56,82,12,c); rect(x+8,298,40,16,GREY_D)
rounded_rect(912,306,56,88,12,GREEN); rect(920,292,40,16,GREY_D)
arc(940,300,52,3.6,5.6,7,(190,160,120))

# Table surface filling the lower half.
polygon([(0,640),(1024,600),(1024,1024),(0,1024)],TABLE)
polygon([(0,640),(1024,600),(1024,648),(0,692)],TABLE_L)
for i in range(5):
    thick_line(0,740+i*64,1024,700+i*64,7,TABLE_D)
# --- Coffee spill: one connected river from the mug toward the viewer.
ellipse(800,812,215,62,COFFEE,-0.06)
ellipse(730,872,205,60,COFFEE,0.06)
ellipse(830,924,215,58,COFFEE,-0.04)
ellipse(700,806,52,13,COFFEE_L,-0.08)
ellipse(880,896,64,14,COFFEE_L,-0.05)
for cx,cy,r in [(560,820,20),(980,760,16),(540,930,14),(700,780,12)]:
    ellipse(cx,cy,r,r*0.55,COFFEE)
# Coffee pawprints leading from spill straight to the cat. Denied anyway.
for cx,cy,rot in [(600,902,0.4),(516,862,-0.3)]:
    ellipse(cx,cy,22,16,COFFEE,rot)
    for dx,dy in [(-24,-16),(-8,-24),(9,-24),(24,-14)]:
        circle(cx+dx,cy+dy,8,COFFEE)

# --- Knocked-over mug on its side, mouth toward viewer-left, handle up.
# Body: horizontal rounded shape, red with cream band.
ellipse(830,724,150,86,RED,0.10)
ellipse(716,736,52,80,RED_D,0.10)
ellipse(712,736,38,64,COFFEE,0.10)
ellipse(712,736,26,48,(64,34,20),0.10)
polygon([(760,652),(920,640),(932,700),(766,716)],CREAM)
ellipse(846,678,44,30,GOLD,0.05)
ellipse(846,686,15,11,RED)
for dx,dy in [(-18,-9),(-6,-16),(7,-16),(18,-9)]: circle(846+dx,678+dy,6,RED)
# Handle sticking up.
ring(952,690,52,64,26,RED_D,0.3)
ring(952,690,52,64,12,RED,0.3)
# Drips + steam curls from the mouth.
curve([(700,700),(664,664),(694,622),(660,586)],10,(206,188,170))
curve([(736,688),(716,646),(750,612),(724,574)],9,(206,188,170))
for cx,cy in [(664,790),(640,838)]:
    ellipse(cx,cy,13,20,COFFEE); circle(cx-4,cy-8,4,COFFEE_L)
# Spoon flung aside.
thick_line(548,806,648,772,13,GREY_L)
ellipse(534,812,34,20,GREY_L,0.5); ellipse(534,812,22,12,GREY,0.5)

# --- The cat: sitting prim and tall, left of the evidence.
# Tail wrapped neatly around front paws (very composed, very innocent).
curve([(120,860),(90,740),(150,640),(250,620)],52,GREY)
curve([(120,860),(200,916),(360,922),(470,884)],48,GREY_D)
for i in range(5):
    t=i/4
    circle(150+300*t,916-24*math.sin(t*3.1),17,GREY if i%2 else GREY_L)
# Body: upright pear, cream chest.
ellipse(340,690,196,236,GREY)
ellipse(340,724,128,178,CREAM)
for dx in (-150,150):
    arc(340+dx,640,52,0.5,2.6,15,GREY_D)
    arc(340+dx,730,46,0.5,2.6,14,GREY_D)
# Front legs straight down, paws together like a choirboy.
thick_line(282,760,278,900,66,GREY)
thick_line(398,760,402,900,66,GREY)
ellipse(278,912,52,32,GREY_L); ellipse(402,912,52,32,GREY_L)
for cx in (278,402):
    for dx in (-26,0,26): thick_line(cx+dx,896,cx+dx,922,6,GREY_D)
# One paw is wet with coffee. Coincidence, obviously.
ellipse(402,918,40,22,COFFEE)
circle(430,946,9,COFFEE)
# Ears.
polygon([(196,352),(172,158),(322,256)],GREY)
polygon([(484,352),(508,158),(358,256)],GREY)
polygon([(216,322),(202,202),(296,266)],PINK)
polygon([(464,322),(478,202),(384,266)],PINK)
# Head.
circle(340,396,188,GREY)
ellipse(340,462,124,88,CREAM)
for dx in (-64,0,64): thick_line(340+dx,232,340+dx,292,15,GREY_D)
for dx in (-172,172):
    thick_line(340+dx,396,340+dx*0.84,396,13,GREY_D)
    thick_line(340+dx,456,340+dx*0.86,444,13,GREY_D)
# Tilted halo, claimed a little too hard.
ring(340,158,102,28,15,GOLD,-0.14)
# Huge innocent eyes looking UP and AWAY from the mug (to the left).
for cx in (264,416):
    ellipse(cx,386,56,70,WHITE)
    circle(cx-20,356,27,INK)
    circle(cx-30,342,10,WHITE)
    circle(cx-8,374,6,WHITE)
    arc(cx,316,56,3.5,5.9,10,INK)
# Brows raised high: who, me?
arc(264,296,50,3.7,5.7,9,GREY_D)
arc(416,296,50,3.7,5.7,9,GREY_D)
# Tiny nose, small flat innocent mouth, blush, whiskers.
polygon([(322,452),(358,452),(340,472)],PINK)
arc(322,478,20,0.2,2.6,7,INK)
arc(358,478,20,0.5,2.9,7,INK)
ellipse(206,470,38,21,PINK); ellipse(474,470,38,21,PINK)
for sign in (-1,1):
    for dy,tilt in [(-14,-24),(4,0),(22,24)]:
        thick_line(340+sign*66,462+dy,340+sign*238,462+dy+tilt,6,WHITE)
# Bow tie: dressed for court, your honour.
polygon([(340,586),(262,548),(262,624)],RED)
polygon([(340,586),(418,548),(418,624)],RED)
circle(340,586,22,RED_D)

# Sparkles of pure innocence around the cat; sweat drop of guilt.
for cx,cy in [(118,420),(566,300),(596,520)]:
    polygon([(cx,cy-22),(cx+6,cy-6),(cx+22,cy),(cx+6,cy+6),
             (cx,cy+22),(cx-6,cy+6),(cx-22,cy),(cx-6,cy-6)],GOLD)
ellipse(548,392,17,26,(140,210,244))
circle(542,382,5,WHITE)

write_png()
