"""Aeris air-quality station enclosure. Units: mm. Parametric CadQuery source.
X = width, Y = depth (0 = front face), Z = up.
Run:  python aeris.py OUTDIR
"""
import sys, itertools, os
import cadquery as cq

# ---------------- PARAMETERS (edit, re-run) ----------------
W, D, R = 210.0, 134.0, 18.0          # outer width, depth, plan corner radius
H_BODY, H_LID = 101.0, 9.0
T, FLOOR = 3.0, 3.0                   # wall, floor
FIT = 0.25                            # FDM clearance per side
LID_BUMP = 0.9                        # lid snap bump (tune: 0.7 loose, 1.1 tight)
PANEL_BUMP = 0.8                      # side panel snap bump
PIN_D, PEG_D = 3.3, 4.8               # bezel pin bulb dia; tray peg dia
TFT_W, TFT_H = 82.0, 55.0             # given
ACT_W, ACT_H = 64.8, 48.6             # typical 3.2in active area
SCREEN_Z = 62.0
PCB_L, PCB_W, PCB_T = 150.0, 90.0, 1.6 # zero PCB, 54 x 33 holes (standard 9 x 15 cm)
PCB_GAP = 6.0                          # room under the board for solder and wires
MQ_PCB_W = 20.5                       # ASSUMED
DUST = (46.0, 30.0, 17.6)             # datasheet
DUST_X, DUST_Z = -56.0, 58.0
BUCK = (43.0, 21.0, 14.0)             # LM2596S module, listed size: MEASURE yours
XW = W / 2 - T                        # inner half width

def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1-x0, y1-y0, z1-z0, centered=False).translate((x0, y0, z0))

def rrect(inset, z0, z1, r=None):
    w, d = W - 2*inset, D - 2*inset
    r = r if r is not None else max(R - inset, 1)
    s = cq.Workplane("XY").box(w, d, z1-z0, centered=(True, False, False)).translate((0, inset, z0))
    return s.edges("|Z").fillet(r)

def cyl(axis, p, d, L):
    v = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[axis]
    return cq.Workplane().add(cq.Solid.makeCylinder(d/2, L, cq.Vector(*p), cq.Vector(*v)))

PARTS, REFS = {}, {}

# ---------------- BODY ----------------
def make_body():
    b = rrect(0, 0, H_BODY).faces("<Z").chamfer(2.5)
    b = b.cut(rrect(T, FLOOR, H_BODY + 1))
    # front: bezel recess, display window, bezel pin holes, low slots
    b = b.cut(box(-48, 48, -1, 1.4, 28, 96))
    b = b.cut(box(-35, 35, -1, T+1, SCREEN_Z-26, SCREEN_Z+26))
    for x in (-30, 30):
        for z in (SCREEN_Z-31, SCREEN_Z+31):
            b = b.cut(cyl("y", (x, -1, z), 3.0, T+3))
    for z in (7.6, 12.4):
        for x0, x1 in ((-65, -22), (-20, 20), (22, 65)):
            b = b.cut(box(x0, x1, -1, T+1, z, z+1.8))
    # right wall: front vents + removable panel opening
    for y0 in (22, 39):
        for i in range(6):
            b = b.cut(box(XW-1, W/2+1, y0, y0+14, 48+i*6.4, 50.8+i*6.4))
    b = b.cut(box(W/2-1.6, W/2+1, 68, 114, 10, 92))
    b = b.cut(box(XW-1, W/2+1, 72, 110, 14, 88))
    # left wall: DHT22 vents + dust-bay exhaust
    for y0 in (23, 43):
        for i in range(5):
            b = b.cut(box(-W/2-1, -XW+1, y0, y0+14, 49+i*7, 52+i*7))
    for i in range(7):
        b = b.cut(box(-W/2-1, -XW+1, 92, 112, 36+i*7, 39+i*7))
    # rear: dust inlet, cap pin holes, MQ vents, DC jack
    b = b.cut(cyl("y", (DUST_X, D-T-1, DUST_Z), 12, T+2))
    for x0, x1 in ((40, 75),):
        for i in range(7):
            b = b.cut(box(x0, x1, D-T-1, D+1, 22+i*6, 25+i*6))
    b = b.cut(cyl("y", (20, D-T-1, 30), 8.2, T+2))
    # lid snap pockets
    for x in (-70, 70):
        b = b.cut(box(x-5.5, x+5.5, T-1.1, T+0.01, 89.3, 93.5))
        b = b.cut(box(x-5.5, x+5.5, D-T-0.01, D-T+1.1, 89.3, 93.5))
    # display ribs: grooves at x = 43 / 46 / 49 (module widths 82.4 / 88.4 / 94.4)
    for s in (-1, 1):
        for x in (41.5, 44.5, 47.5, 50.5):
            b = b.union(box(s*x-0.55, s*x+0.55, T-0.01, 6.5, FLOOR-0.01, 94))
    # DHT22 slide-in rails + stops (bare 15.1 x 25.1 x 7.7 body)
    yc = 40
    for s in (-1, 1):
        b = b.union(box(-XW-0.01, -92, min(yc+s*7.8, yc+s*9.3), max(yc+s*7.8, yc+s*9.3), FLOOR-0.01, 76))
        b = b.union(box(-93.6, -92, min(yc+s*6.6, yc+s*7.9), max(yc+s*6.6, yc+s*7.9), 50, 76))
        b = b.union(box(-XW-0.01, -94, min(yc+s*5, yc+s*7.9), max(yc+s*5, yc+s*7.9), FLOOR-0.01, 50))
    # Sharp carrier channels on the rear wall + floor-grounded stops
    yi = D - T
    for sg in (-1, 1):
        def xr(a, c): return (min(DUST_X+sg*a, DUST_X+sg*c), max(DUST_X+sg*a, DUST_X+sg*c))
        b = b.union(box(*xr(28.3, 30), yi-4.4, yi+0.01, FLOOR-0.01, 86))
        b = b.union(box(*xr(26.5, 28.4), yi-4.4, yi-2.8, FLOOR-0.01, 86))
        b = b.union(box(*xr(25, 28.4), yi-4.4, yi+0.01, FLOOR-0.01, DUST_Z-28))
    return add_built_ins(b)

def snap(axis, edge, out, along, zb, t):
    """Upright snap finger beside a board edge, plus two solid rests under that edge.
    axis: the direction the finger bends. out: +1/-1, away from the board."""
    def bx(a0, a1, c0, c1, z0, z1):
        a0, a1 = sorted((edge+out*a0, edge+out*a1))
        return box(a0, a1, c0, c1, z0, z1) if axis == "x" else box(c0, c1, a0, a1, z0, z1)
    top = zb + PCB_T + 0.3
    s = bx(FIT, FIT+t, along-4, along+4, FLOOR-0.01, top+1.6)
    pts = [(edge+out*(FIT+0.01), top), (edge-out*0.6, top+0.4), (edge+out*(FIT+0.01), top+1.6)]
    if axis == "x":
        hook = cq.Workplane("XZ").polyline(pts).close().extrude(8).translate((0, along+4, 0))
    else:
        hook = cq.Workplane("YZ").polyline(pts).close().extrude(8).translate((along-4, 0, 0))
    s = s.union(hook)
    for c in (-7, 7):
        s = s.union(bx(-2.0, 0.6, along+c-2, along+c+2, FLOOR-0.01, zb))
    return s

def add_built_ins(b):
    # zero PCB: six snap fingers on the long edges, two end stops
    cx, cy = pcb_centre()
    zb = FLOOR + PCB_GAP
    for dx in (-60, 0, 60):
        for sg in (-1, 1):
            b = b.union(snap("y", cy+sg*PCB_W/2, sg, cx+dx, zb, 1.6))
    for sg in (-1, 1):
        a, c = sorted((cx+sg*(PCB_L/2+0.3), cx+sg*(PCB_L/2+1.9)))
        b = b.union(box(a, c, cy-15, cy+15, FLOOR-0.01, zb+3))
    # buck converter: four snap fingers, two end stops
    bx, by = BUCK_C
    for dy in (-12, 12):
        for sg in (-1, 1):
            b = b.union(snap("x", bx+sg*BUCK[1]/2, sg, by+dy, zb, 1.2))
    for sg in (-1, 1):
        a, c = sorted((by+sg*(BUCK[0]/2+0.3), by+sg*(BUCK[0]/2+1.9)))
        b = b.union(box(bx-5, bx+5, a, c, FLOOR-0.01, zb+3))
    # MQ sensor slots
    g = MQ_PCB_W/2 + 0.2
    for yc in MQ_Y:
        for sg in (-1, 1):
            def yr(a, c): return (min(yc+sg*a, yc+sg*c), max(yc+sg*a, yc+sg*c))
            post = box(MQ_X-2.2, MQ_X+3.2, *yr(g-1.45, g+2.4), FLOOR-0.01, FLOOR+25)
            b = b.union(post.cut(box(MQ_X-0.1, MQ_X+1.8, *yr(g-2, g), FLOOR+15, FLOOR+40)))
    # dust inlet hood: open downwards at 45 degrees so it prints without support
    def side(x0, x1):
        return (cq.Workplane("YZ").polyline([(D-0.01, 28), (D+8, 36), (D+8, 73), (D-0.01, 73)])
                .close().extrude(x1-x0).translate((x0, 0, 0)))
    hood = side(DUST_X-15, DUST_X+15).cut(box(DUST_X-11.8, DUST_X+11.8, D-1, D+6.4, 10, 71))
    return b.union(hood)

# ---------------- TRAYS (x0,x1,y0,y1) ----------------
PCB_TRAY = (-91, 65, 11, 107)
BUCK_C = (83.0, 34.0)        # buck tray centre, in the strip right of the PCB
MQ_X = 71.0                  # MQ board front face; sensor cans point right
MQ_Y = (79.0, 107.0)

def corners(t, i):
    x0, x1, y0, y1 = t
    return [(x, y) for x in (x0+i, x1-i) for y in (y0+i, y1-i)]

PEGS = corners(PCB_TRAY, 3.5) + \
       [(BUCK_C[0]+sx*11.5, BUCK_C[1]+sy*22.5) for sx in (-1, 1) for sy in (-1, 1)] + \
       [(MQ_X+7.5, y+d) for y in MQ_Y for d in (-8, 8)]
FEET = [(x, y) for x in (-84, 84) for y in (22, D-22)]

def holes(s, pts, z0, z1, d=PEG_D+0.2):
    for x, y in pts:
        s = s.cut(cyl("z", (x, y, z0-1), d, z1-z0+2))
    return s

def pcb_centre():
    return ((PCB_TRAY[0]+PCB_TRAY[1])/2, (PCB_TRAY[2]+PCB_TRAY[3])/2)

def make_pcb_tray():
    x0, x1, y0, y1 = PCB_TRAY
    cx, cy = pcb_centre()
    s = box(x0, x1, y0, y1, FLOOR, FLOOR+2.6)
    s = s.cut(box(cx-55, cx+55, cy-32, cy+32, FLOOR-1, FLOOR+4))        # saves plastic
    for x in (cx-60, cx, cx+60):                                          # clip holes
        for y in (cy-PCB_W/2, cy+PCB_W/2):
            s = s.cut(box(x-1.45, x+1.45, y-1.45, y+1.45, FLOOR-1, FLOOR+4))
    s = holes(s, corners(PCB_TRAY, 3.5), FLOOR, FLOOR+2.6)
    for sg in (-1, 1):                                                    # end stops
        a, c = cx+sg*(PCB_L/2+0.3), cx+sg*(PCB_L/2+1.9)
        s = s.union(box(min(a, c), max(a, c), cy-15, cy+15, FLOOR+2.59, FLOOR+2.6+PCB_GAP+2))
    return s

def turn_buck(s):
    return s.rotate((0, 0, 0), (0, 0, 1), 90).translate((BUCK_C[0], BUCK_C[1], 0))

def make_buck_tray():
    s = box(-26, 26, -15, 15, FLOOR, FLOOR+2.6)
    for x in (-14, 14):
        for off in (BUCK[1]/2, -BUCK[1]/2):
            s = s.cut(box(x-1.45, x+1.45, off-1.45, off+1.45, FLOOR-1, FLOOR+4))
    s = holes(s, corners((-26, 26, -15, 15), 3.5), FLOOR, FLOOR+2.6)
    return turn_buck(s)

def make_clip(ledge, e):
    """Flat-printed edge clip. Peg at x=0; board edge at x=e (board on +x side)."""
    h = ledge + 1.6 + 0.3
    pts = [(-1.4, -2.4), (1.4, -2.4), (1.4, 0), (e+2.0, 0), (e+2.0, ledge), (e, ledge),
           (e, h), (e+0.9, h), (e-0.4, h+1.6), (e-2.8, h+1.6), (e-2.8, 0), (-1.4, 0)]
    return cq.Workplane("XZ").polyline(pts).close().extrude(2.8).translate((0, 1.4, 0))

def make_mq(yc):
    s = box(MQ_X-4, MQ_X+11, yc-13.5, yc+13.5, FLOOR, FLOOR+3)
    g = MQ_PCB_W/2 + 0.2
    for sg in (-1, 1):
        def yr(a, c): return (min(yc+sg*a, yc+sg*c), max(yc+sg*a, yc+sg*c))
        post = box(MQ_X-2.2, MQ_X+3.2, *yr(g-1.45, g+2.4), FLOOR+2.9, FLOOR+25)
        post = post.cut(box(MQ_X-0.1, MQ_X+1.8, *yr(g-2, g), FLOOR+15, FLOOR+40))
        s = s.union(post)
    return holes(s, [(MQ_X+7.5, yc-8), (MQ_X+7.5, yc+8)], FLOOR, FLOOR+3)

# ---------------- LID ----------------
def make_lid():
    z0 = H_BODY
    s = rrect(0, z0, z0+H_LID).faces(">Z").edges().fillet(5)
    s = s.cut(rrect(T+FIT+1.6, z0-1, z0+H_LID-2.8))
    skirt = rrect(T+FIT, z0-4, z0+0.01).cut(rrect(T+FIT+1.6, z0-5, z0+1))
    for x in (-70, 70):
        skirt = skirt.cut(box(x-6, x+6, -1, D+1, z0-6, z0))
    s = s.union(skirt)
    for x in (-70, 70):
        for front in (True, False):
            ya = T+FIT if front else D-T-FIT-1.6
            tab = box(x-5, x+5, ya, ya+1.6, z0-12, z0+0.01)
            face = T+FIT if front else D-T-FIT
            o = -1 if front else 1
            face = face + (0.01 if front else -0.01)
            bump = (cq.Workplane("YZ").polyline([(face, z0-11.4), (face+o*LID_BUMP, z0-10.5),
                    (face+o*LID_BUMP, z0-9.4), (face, z0-8.2)]).close().extrude(10).translate((x-5, 0, 0)))
            s = s.union(tab).union(bump)
    for y in range(72, 117, 9):
        s = s.cut(box(-72, 72, y, y+3.4, z0-1, z0+H_LID+1))
    groove = rrect(9, z0+H_LID-0.6, z0+H_LID+1).cut(rrect(9.8, z0+H_LID-2, z0+H_LID+2))
    s = s.cut(groove)
    s = s.cut(box(-10, 10, D-1.2, D+1, z0-0.01, z0+1.5))     # pry notch
    return s

# ---------------- SMALL PARTS ----------------
def make_panel():
    x = W/2
    s = box(x-1.6, x, 68.2, 113.8, 10.2, 91.8)
    s = s.union(box(x-T, x-1.59, 72+FIT, 110-FIT, 14+FIT, 88-FIT))
    for y in (80, 102):
        for top in (True, False):
            z = 88-FIT if top else 14+FIT
            o = 1 if top else -1
            tab = box(x-9, x-T+0.01, y-4, y+4, min(z, z-o*1.2), max(z, z-o*1.2))
            bump = (cq.Workplane("XZ").polyline([(x-T-0.1, z-o*0.01), (x-T-0.7, z+o*PANEL_BUMP),
                    (x-T-1.3, z+o*PANEL_BUMP), (x-T-2.6, z-o*0.01)]).close().extrude(8).translate((0, y+4, 0)))
            s = s.union(tab).union(bump)
    for y0 in (75, 93):
        for i in range(9):
            s = s.cut(box(x-T-0.01, x+1, y0, y0+14, 22+i*7, 24.8+i*7))
    s = s.cut(box(x-1.2, x+1, 85, 97, 10, 12.5))            # fingernail notch
    return s

def make_bezel():
    s = box(-47.8, 47.8, -0.8, 1.4, 28.2, 95.8).edges("|Y").fillet(3)
    win = (cq.Workplane("XZ", origin=(0, -0.8, SCREEN_Z)).rect(ACT_W+3.2, ACT_H+3.2)
           .workplane(offset=-2.2).rect(ACT_W+0.8, ACT_H+0.8).loft())
    s = s.cut(win)
    for x in (-30, 30):
        for z in (SCREEN_Z-31, SCREEN_Z+31):
            pin = cyl("y", (x, 1.39, z), 2.8, 2.5).union(cyl("y", (x, 3.05, z), PIN_D, 0.8))
            pin = pin.cut(box(x-0.4, x+0.4, 1.8, 6, z-3, z+3))
            s = s.union(pin)
    return s

def make_jaw(sg):
    g = 43.0
    def b(a, c, y0, y1, z0, z1): return box(min(sg*a, sg*c), max(sg*a, sg*c), y0, y1, z0, z1)
    s = b(g-0.8, g+0.8, 3.2, 6.61, FLOOR, 92)                      # tongue
    s = s.union(b(g-1.6, g+0.8, 6.6, 9.81, FLOOR, 92))             # web
    s = s.union(b(g-5.3, g+0.8, 9.8, 11.0, SCREEN_Z-TFT_H/2, 92))  # rear lip
    s = s.union(b(g-5.3, g-1.59, 6.6, 9.81, SCREEN_Z-TFT_H/2-3, SCREEN_Z-TFT_H/2))  # foot
    return s

def to_rear(s, y_wall):
    return s.rotate((0, 0, 0), (0, 0, 1), -90).translate((DUST_X, y_wall, DUST_Z))

def make_carrier():
    s = box(0, 2.4, -28, 28, -28, 28)
    s = s.cut(cyl("x", (-1, 0, 0), 12, 5))
    hy, hz = DUST[1]/2+0.2, DUST[0]/2+0.2
    xa = 2.39
    walls = box(xa, xa+10, -hy-1.6, hy+1.6, -hz-1.6, hz+1.6).cut(box(xa-1, xa+11, -hy, hy, -hz, hz))
    walls = walls.cut(box(xa, xa+11, -7, 7, -30, 30)).cut(box(xa, xa+11, -30, 30, -9, 9))
    s = s.union(walls)
    for o in (-1, 1):                                              # two long snap arms
        f = o*hy
        arm = box(xa, xa+DUST[2]+2.2, min(f, f+o*1.6), max(f, f+o*1.6), -4, 4)
        hook = (cq.Workplane("XY").polyline([(xa+DUST[2]+0.2, f+o*0.01), (xa+DUST[2]+1.0, f-o*0.8),
                (xa+DUST[2]+2.2, f+o*0.01)]).close().extrude(8).translate((0, 0, -4)))
        s = s.union(arm).union(hook)
    return to_rear(s, D-T-0.05)

def make_cap():
    s = box(-8, 0, -15, 15, -22, 14).edges("|X").fillet(1.5)
    s = s.cut(box(-6.4, 1, -11.6, 11.6, -30, 12))
    for dy in (-13.4, 13.4):
        pin = cyl("x", (-0.01, dy, 8), 2.8, 2.6).union(cyl("x", (1.7, dy, 8), 3.2, 0.8))
        s = s.union(pin)
    return to_rear(s, D)

def make_foot(x, y):
    return (cyl("z", (x, y, -5), 14, 5).faces("<Z").chamfer(1)
            .union(cyl("z", (x, y, -0.01), 5.0, 2.9)))

# ---------------- ASSEMBLY ----------------
def build():
    P = PARTS
    P["body"] = make_body()
    P["lid"] = make_lid()
    P["side_panel"] = make_panel()
    P["display_bezel"] = make_bezel()
    P["display_jaw_left"] = make_jaw(-1)
    P["display_jaw_right"] = make_jaw(1)
    P["sharp_carrier"] = make_carrier()

    C = REFS
    C["TFT_PCB"] = box(-41, 41, 8, 9.6, SCREEN_Z-27.5, SCREEN_Z+27.5)
    C["TFT_glass"] = box(-36, 36, 3.1, 8, SCREEN_Z-25.5, SCREEN_Z+25.5)
    cx, cy = pcb_centre()
    zb = FLOOR+PCB_GAP
    C["ZERO_PCB"] = box(cx-PCB_L/2, cx+PCB_L/2, cy-PCB_W/2, cy+PCB_W/2, zb, zb+PCB_T)
    C["ESP32_on_headers"] = box(cx-40, cx-11.5, cy-26, cy+26, zb+PCB_T+8.5, zb+PCB_T+13.5)
    C["LM2596S"] = turn_buck(box(-BUCK[0]/2, BUCK[0]/2, -BUCK[1]/2, BUCK[1]/2, FLOOR+PCB_GAP, FLOOR+PCB_GAP+BUCK[2]))
    C["GP2Y1014"] = to_rear(box(2.4, 2.4+DUST[2], -15, 15, -23, 23).cut(
        cyl("x", (1, 0, 0), 9, DUST[2]+4)), D-T-0.05)
    for n, yc in zip(("MQ135", "MQ9"), MQ_Y):
        C[n+"_PCB"] = box(MQ_X, MQ_X+1.6, yc-MQ_PCB_W/2, yc+MQ_PCB_W/2, FLOOR+15, FLOOR+47)
        C[n+"_can"] = cyl("x", (MQ_X+1.6, yc, FLOOR+33), 20, 18)
    C["DHT22"] = box(-101.8, -94.1, 32.45, 47.55, 50, 75.1)

def export(out):
    build()
    os.makedirs(f"{out}/stl", exist_ok=True)
    # print orientation per part: (axis, angle)
    ORI = {"lid": ((1, 0, 0), 180), "side_panel": ((0, 1, 0), 90), "display_bezel": ((1, 0, 0), 90),
           "display_jaw_left": ((0, 1, 0), 90), "display_jaw_right": ((0, 1, 0), -90),
           "clip": ((1, 0, 0), 90), "sharp_carrier": ((1, 0, 0), 90), "dust_inlet_cap": ((1, 0, 0), -90)}
    done = set()
    for n, s in PARTS.items():
        base = n.rsplit("_", 1)[0] if n[-1].isdigit() else n
        if base in done: continue
        done.add(base)
        p = s
        if base.endswith("clip"):
            p = make_clip(PCB_GAP if base.startswith("pcb") else 3.0, 0.0).rotate((0, 0, 0), (1, 0, 0), 90)
        elif base in ORI:
            p = s.rotate((0, 0, 0), ORI[base][0], ORI[base][1])
        elif base == "foot":
            p = s
        bb = p.val().BoundingBox()
        p = p.translate((-bb.center.x, -bb.center.y, -bb.zmin))
        qty = sum(1 for k in PARTS if (k.rsplit("_", 1)[0] if k[-1].isdigit() else k) == base)
        if base == "mq_bracket": qty = 2
        cq.exporters.export(p, f"{out}/stl/{base}_x{qty}.stl", tolerance=0.03, angularTolerance=0.15)
    for tag, expl in (("assembled", False), ("exploded", True)):
        a = cq.Assembly(name=f"Aeris_{tag}")
        for n, s in {**PARTS, **{"REF_"+k: v for k, v in REFS.items()}}.items():
            off = explode(n) if expl else (0, 0, 0)
            a.add(s, name=n, loc=cq.Location(cq.Vector(*off)))
        a.export(f"{out}/Aeris_{tag}.step")

def explode(n):
    n = n.replace("REF_", "")
    if n == "lid": return (0, 0, 180)
    if n == "body": return (0, 0, 0)
    if n == "side_panel": return (100, 0, 0)
    if n == "display_bezel": return (0, -110, 0)
    if n.startswith("display_jaw"): return (-20 if "left" in n else 20, -10, 140)
    if n.startswith("TFT"): return (0, -55, 0)
    if n.startswith("foot"): return (0, 0, -45)
    if n == "dust_inlet_cap": return (0, 80, 0)
    if n == "sharp_carrier": return (-30, 40, 100)
    if n == "GP2Y1014": return (-30, 25, 140)
    if n.startswith("mq_bracket"): return (60, 20, 90)
    if n.startswith("MQ"): return (60, 20, 120)
    if n == "DHT22": return (-60, 0, 90)
    if n == "pcb_tray": return (0, -20, 70)
    if n.startswith("pcb_clip"): return (0, -20, 92)
    if n == "ZERO_PCB": return (0, -20, 115)
    if n.startswith("ESP"): return (0, -20, 140)
    if n == "buck_tray": return (60, -30, 90)
    if "clip" in n: return (60, -30, 107)
    return (60, -30, 128)

def check():
    items = {**PARTS, **REFS}
    bbs = {k: v.val().BoundingBox() for k, v in items.items()}
    for (a, sa), (b, sb) in itertools.combinations(items.items(), 2):
        A, B = bbs[a], bbs[b]
        if A.xmax <= B.xmin or B.xmax <= A.xmin or A.ymax <= B.ymin or B.ymax <= A.ymin or A.zmax <= B.zmin or B.zmax <= A.zmin:
            continue
        v = sum(s.Volume() for s in sa.intersect(sb).solids().vals())
        if v > 0.5: print(f"OVERLAP {a} / {b}: {v:.1f} mm3")
    for k, v in PARTS.items():
        n = len(v.solids().vals())
        if n != 1 or not v.val().isValid(): print("BAD PART", k, n, v.val().isValid())

if __name__ == "__main__":
    out = sys.argv[1]
    export(out)
    check()
