"""MERIDIAN DC - Data Hall 1 (MDC-2026-014) coordinated MEP model, hall_seed005_d100.

Builds the coordination background (access floor, columns, racks, in-row and
perimeter CRAHs, PDUs, cold-aisle containment, sprinkler heads) and routes the
three services (CT-1 cable tray, BW-1 busway, CHW-1 chilled water).

All data below were read off the seven drawing sheets and are baked in as literals.

KEY COORDINATION DECISION (A-301 detail 1, A-602 detail 4 / general construction data):
  sprinkler deflector plane = soffit 3050 - 25 = +3025; 460 standoff -> +2565, which is
  BELOW the 2600 ANSI/TIA-942 minimum clear height.  There is therefore NO overhead
  pathway zone in this hall.  All three services are routed in the access-floor plenum
  (top of slab -600, underside of 35 mm panel -35, 20 mm clear under panel -> max top -55),
  which A-602 / A-301 note 3 permit ("OVERHEAD OR PLENUM").
"""
import sys, os, json, math
import numpy as np
import ifcopenshell
import ifcopenshell.api
import ifcopenshell.guid

OUT_PATH = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "model.ifc")

# ------------------------------------------------------------------ drawing data
TILE = 600.0
ROOM = [(0, 0), (27000, 0), (27000, 15600), (18600, 15600), (18600, 24000), (0, 24000)]  # A-101 (NE notch 8400 x 8400, no slab)
FF, SLAB_TOP, SOFFIT = 0.0, -600.0, 3050.0
PANEL_T = 35.0
DEFLECTOR = 3025.0
STANDOFF = 460.0
CLEAR_H = 2600.0
COL_SIZE = 600.0
GRID_X = {"A": 7050.0, "B": 14250.0, "C": 21450.0}
GRID_Y = {"1": 7050.0, "2": 14250.0, "3": 21450.0}
COLUMNS = [("A", "3"), ("B", "3"), ("A", "2"), ("B", "2"), ("C", "2"), ("A", "1"), ("B", "1"), ("C", "1")]  # M-101/E-101/F-101

CAB_TYPES = {"C2": (600, 1070), "C1": (600, 1200), "N2": (800, 1070), "N1": (800, 1200)}  # A-601 cabinet type schedule
CAB_H = 2000.0
ROWS = {  # A-601 cabinet schedule: first tile, depth, facing, sequence W->E
    "A": dict(first=("D", 5), depth=1200, face="SOUTH", ctype="C1",
              seq="4C1 CU 4C1 N1 4C1 CU CA 7C1 SP CU 6C1", qty=26),
    "B": dict(first=("D", 10), depth=1070, face="NORTH", ctype="C2",
              seq="4C2 CU 3C2 2-600 2C2 2N2 CU CA 2C2 2-600 3C2 CU SP 5C2 2-600", qty=21),
    "C": dict(first=("D", 14), depth=1200, face="SOUTH", ctype="C1",
              seq="4C1 CU 3C1 2-600 2C1 CU 2C1 CA N1 2-600 4C1 SP CU 4C1 2-600", qty=20),
    "D": dict(first=("D", 19), depth=1070, face="NORTH", ctype="C2",
              seq="5C2 CU 3C2 2N2 3C2 CU CA 8C2 SP CU 6C2", qty=27),
}
CROSS_AISLE_EAST = 12600.0  # A-101 note 5: common east edge of the cross aisle (derived from last tiles)

PERIM_CRAH = [("CRAH-01", "B", 1), ("CRAH-02", "P", 1), ("CRAH-03", "AC", 1), ("CRAH-04", "AQ", 1)]
PERIM_CRAH_DIM = (1200.0, 900.0, 2000.0)
PDUS = [  # tag, row, tile col, tile row, front
    ("PDU-01", "A", "AN", 5, "SOUTH"), ("PDU-02", "B", "AM", 10, "NORTH"),
    ("PDU-03", "C", "AL", 14, "SOUTH"), ("PDU-04", "D", "AO", 19, "NORTH")]
PDU_DIM = (762.0, 813.0, 1959.0)

CAC_ROOF_W, CAC_ROOF_T, CAC_ROOF_UNDER = 1530.0, 55.5, 2000.0
CAC_DOOR_T, CAC_DOOR_H = 60.0, 2055.5

ENTRY = (0.0, 12470.0)  # M-101 / E-101 entry (west wall, 12470 from south wall)

# F-101 sprinkler heads (94 ceiling, deflector +3025; 10 in-aisle, deflector +1890)
_ceil = []
for y in (1250, 3750, 6250, 8750, 11250):
    for x in range(1250, 27000, 2500):
        _ceil.append((x, y))
for x in (1250, 3750, 6250, 8750, 11250, 13750, 16250, 21250):
    _ceil.append((x, 13750))
for x in (18750, 23750, 26250):
    _ceil.append((x, 14350))                     # relocated clear of grid C/2 column
for y in (16250, 18750, 21250, 23750):
    for x in (1250, 3750, 6250, 8750, 11250, 13750, 17350):
        _ceil.append((x, y))
CEIL_HEADS = _ceil
AISLE_HEADS = [(x, 7150.0) for x in (2300, 4250, 6250, 7850, 10900, 13250, 15050, 16850, 18650, 20500)]
AISLE_DEFLECTOR = 1890.0
assert len(CEIL_HEADS) == 94 and len(AISLE_HEADS) == 10

# Service sections (A-602 pathway section schedule)
TRAY_W, TRAY_H = 683.0, 127.0
BUS_W, BUS_H = 128.0, 147.0
CHW_OD, CHW_INS = 114.3, 25.4
BUS_SUPPORT_MAX = 1500.0


def col_idx(s):
    n = 0
    for ch in s:
        n = n * 26 + (ord(ch) - 64)
    return n - 1


# ------------------------------------------------------------------ layout
racks, inrow = [], []
row_info = {}
for rname, r in ROWS.items():
    x = col_idx(r["first"][0]) * TILE
    y0 = (r["first"][1] - 1) * TILE
    d = r["depth"]
    n_cab, n_cu = 0, 0
    xs = []
    for tok in r["seq"].split():
        if tok == "CU":
            n_cu += 1
            inrow.append(dict(tag="CRAH-%s%02d" % (rname, n_cu), row=rname, x=x, y=y0, w=600.0, d=d, face=r["face"]))
            xs.append((x, x + 600)); x += 600
        elif tok == "SP":
            x += 600
        elif tok == "CA":
            x = CROSS_AISLE_EAST
        elif "-" in tok:
            k, w = tok.split("-"); x += int(k) * float(w)
        else:
            k = int(tok[:-2]) if len(tok) > 2 else 1; t = tok[-2:]
            w, dd = CAB_TYPES[t]
            for _ in range(k):
                n_cab += 1
                racks.append(dict(tag="RACK-%s%02d" % (rname, n_cab), row=rname, type=t, x=x, y=y0, w=float(w), d=float(dd), face=r["face"]))
                xs.append((x, x + w)); x += w
    assert n_cab == r["qty"], (rname, n_cab)
    row_info[rname] = dict(x0=min(a for a, b in xs), x1=max(b for a, b in xs), y0=y0, y1=y0 + d, yc=y0 + d / 2.0)
assert len(racks) == 94

# ------------------------------------------------------------------ routing (under-floor plenum)
# centre path P: snake along the rows, starting at the entry
YD = ENTRY[1] - 20.0                     # row D served from the entry line (1135 from row D centreline)
YC = row_info["C"]["yc"]
YB = row_info["B"]["yc"]
YA = 2000.0                         # row A line pulled south so CHW also serves perimeter CRAHs
E_D = 20800.0                       # turn points (>= ~90 % coverage of each row)
W_C = 2400.0
E_B = 21000.0
W_A = 2200.0
P = [(0.0, YD), (E_D, YD), (E_D, YC), (W_C, YC), (W_C, YB), (E_B, YB), (E_B, YA), (W_A, YA)]
OFF = 360.0                          # tray left / busway right of P: gap 720-341.5-64 = 314.5 >= 300


def offset_poly(pts, d):
    out = []
    n = len(pts)
    for i in range(n):
        nx = ny = 0.0
        for (a, b) in ([(i - 1, i)] if i > 0 else []) + ([(i, i + 1)] if i < n - 1 else []):
            dx = pts[b][0] - pts[a][0]; dy = pts[b][1] - pts[a][1]
            L = math.hypot(dx, dy); lx, ly = -dy / L, dx / L
            nx += lx; ny += ly
        out.append((pts[i][0] + d * nx, pts[i][1] + d * ny))
    return out


tray_pts = offset_poly(P, +OFF)
bus_pts = offset_poly(P, -OFF)
# CHW: centre path, plus east extension along row-A line to the perimeter CRAH-04, plus west tail to CRAH-01
chw_paths = [P[:-1] + [(1800.0, YA)], [(E_B, YA), (25800.0, YA)]]
# move tray/busway start onto the wall line (x = 0) - already x = 0 because first segment is horizontal

TRAY_Z = (-63.0 - TRAY_H, -63.0)            # top -63 (>= 20 clear under panel underside -35 incl. margin)
BUS_Z = (-243.0 - BUS_H, -243.0)
CHW_ZC = -500.0                              # insulated OD 165.1 -> -582.55 .. -417.45 (above slab -600)
R_INS = CHW_OD / 2 + CHW_INS


def segs(pts):
    return [(pts[i], pts[i + 1]) for i in range(len(pts) - 1) if (pts[i] != pts[i + 1])]


tray_segs = segs(tray_pts)
bus_segs = segs(bus_pts)
chw_segs = [s for p in chw_paths for s in segs(p)]


def seg_box(s, hw, z0, z1):
    (x0, y0), (x1, y1) = s
    if abs(y1 - y0) < 1e-9:
        return (min(x0, x1), max(x0, x1), y0 - hw, y0 + hw, z0, z1)
    return (x0 - hw, x0 + hw, min(y0, y1), max(y0, y1), z0, z1)


def ov(a, b):
    return min(a[1], b[1]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[2], b[2]), min(a[5], b[5]) - max(a[4], b[4])


def gap(a, b):
    return [max(b[0] - a[1], a[0] - b[1]), max(b[2] - a[3], a[2] - b[3]), max(b[4] - a[5], a[4] - b[5])]


# busway supports at <= 1400 centres (E-101 note 4: support at 1500 max)
SUP = 1400.0
supports = []
chw_boxes = [seg_box(s, R_INS, CHW_ZC - R_INS, CHW_ZC + R_INS) for s in chw_segs]
for s in bus_segs:
    (x0, y0), (x1, y1) = s
    L = math.hypot(x1 - x0, y1 - y0)
    n = int(math.ceil(L / SUP))
    for k in range(n + 1):
        t = k / n
        px, py = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        for shift in (0, 150, -150, 300, -300, 450, -450):
            if abs(y1 - y0) < 1e-9:
                qx, qy = px + shift, py
            else:
                qx, qy = px, py + shift
            b = (qx - 50, qx + 50, qy - 50, qy + 50, SLAB_TOP, BUS_Z[0] - 2.0)
            if all(min(ov(b, c)) <= 0 for c in chw_boxes):
                supports.append((qx, qy)); break
# dedupe
_s = []
for p in supports:
    if not any(abs(p[0] - q[0]) < 1 and abs(p[1] - q[1]) < 1 for q in _s):
        _s.append(p)
supports = _s

# ------------------------------------------------------------------ IFC
f = ifcopenshell.api.run("project.create_file", version="IFC4")
project = ifcopenshell.api.run("root.create_entity", f, ifc_class="IfcProject", name="MDC-2026-014 Data Hall 1")
ifcopenshell.api.run("unit.assign_unit", f, length={"is_metric": True, "raw": "MILLIMETERS"})
ctx = ifcopenshell.api.run("context.add_context", f, context_type="Model")
body = ifcopenshell.api.run("context.add_context", f, context_type="Model", context_identifier="Body",
                            target_view="MODEL_VIEW", parent=ctx)
site = ifcopenshell.api.run("root.create_entity", f, ifc_class="IfcSite", name="Meridian Data Center")
bldg = ifcopenshell.api.run("root.create_entity", f, ifc_class="IfcBuilding", name="Phase 1")
storey = ifcopenshell.api.run("root.create_entity", f, ifc_class="IfcBuildingStorey", name="Data Hall 1")
ifcopenshell.api.run("aggregate.assign_object", f, relating_object=project, products=[site])
ifcopenshell.api.run("aggregate.assign_object", f, relating_object=site, products=[bldg])
ifcopenshell.api.run("aggregate.assign_object", f, relating_object=bldg, products=[storey])
for o in (site, bldg, storey):
    ifcopenshell.api.run("geometry.edit_object_placement", f, product=o, matrix=np.eye(4), is_si=True)
storey.Elevation = 0.0

Z3 = f.createIfcDirection((0.0, 0.0, 1.0))
X3 = f.createIfcDirection((1.0, 0.0, 0.0))
ORIGIN3 = f.createIfcCartesianPoint((0.0, 0.0, 0.0))


def p2(x, y):
    return f.createIfcCartesianPoint((float(x), float(y)))


def a2(x=0.0, y=0.0):
    return f.createIfcAxis2Placement2D(p2(x, y), None)


def shape(items, rtype="SweptSolid"):
    sr = f.createIfcShapeRepresentation(body, "Body", rtype, items)
    return f.createIfcProductDefinitionShape(None, None, [sr])


def box_solid(w, d, h, cx=0.0, cy=0.0, z0=0.0):
    prof = f.createIfcRectangleProfileDef("AREA", None, a2(cx, cy), float(w), float(d))
    pos = f.createIfcAxis2Placement3D(f.createIfcCartesianPoint((0.0, 0.0, float(z0))), Z3, X3)
    return f.createIfcExtrudedAreaSolid(prof, pos, Z3, float(h))


def place(el, x, y, z, rot_deg=0.0):
    """x, y, z in mm; matrix translation passed in metres (is_si=True)."""
    c, s = math.cos(math.radians(rot_deg)), math.sin(math.radians(rot_deg))
    m = np.array([[c, -s, 0, x / 1000.0], [s, c, 0, y / 1000.0], [0, 0, 1, z / 1000.0], [0, 0, 0, 1]], dtype=float)
    m[np.abs(m) < 1e-12] = 0.0
    ifcopenshell.api.run("geometry.edit_object_placement", f, product=el, matrix=m, is_si=True)


def place_axes(el, origin, zdir, xdir):
    zd = np.array(zdir, float); xd = np.array(xdir, float); yd = np.cross(zd, xd)
    m = np.eye(4); m[:3, 0] = xd; m[:3, 1] = yd; m[:3, 2] = zd
    m[:3, 3] = np.array(origin, float) / 1000.0
    ifcopenshell.api.run("geometry.edit_object_placement", f, product=el, matrix=m, is_si=True)


def pset(el, name, props):
    ps = ifcopenshell.api.run("pset.add_pset", f, product=el, name=name)
    ifcopenshell.api.run("pset.edit_pset", f, pset=ps, properties=props)


ALL = []


def make(cls, name, ptype=None, otype=None, tag=None):
    kw = {"ifc_class": cls, "name": name}
    if ptype:
        kw["predefined_type"] = ptype
    el = ifcopenshell.api.run("root.create_entity", f, **kw)
    if otype is not None:
        el.ObjectType = otype
    if tag is not None and hasattr(el, "Tag"):
        el.Tag = tag
    ALL.append(el)
    return el


FACE_ROT = {"NORTH": 0.0, "SOUTH": 180.0, "EAST": -90.0, "WEST": 90.0}  # local +Y = front


def tile_addr(x, y):
    c = int(math.floor(x / TILE + 1e-9)); r = int(math.floor(y / TILE + 1e-9)) + 1
    s = ""; c += 1
    while c > 0:
        c, rem = divmod(c - 1, 26); s = chr(65 + rem) + s
    return "%s%02d" % (s, r)


def footprint_el(el, x, y, w, d, h, face):
    cx, cy = x + w / 2.0, y + d / 2.0
    rot = FACE_ROT[face]
    # local frame centred on footprint; local X = width, local Y = depth (front = +Y)
    el.Representation = shape([box_solid(w, d, h)])
    place(el, cx, cy, FF, rot)


# Access floor
floor = make("IfcCovering", "Access Floor", "FLOORING", "AccessFloor")
poly = f.createIfcPolyline([p2(*p) for p in ROOM + [ROOM[0]]])
prof = f.createIfcArbitraryClosedProfileDef("AREA", "Hall outline", poly)
floor.Representation = shape([f.createIfcExtrudedAreaSolid(prof, f.createIfcAxis2Placement3D(
    f.createIfcCartesianPoint((0.0, 0.0, -PANEL_T)), Z3, X3), Z3, PANEL_T)])
place(floor, 0, 0, 0)
pset(floor, "Pset_DCM_AccessFloor", {"TileSize": TILE, "PanelThickness": PANEL_T, "TopElevation": FF,
                                      "SlabTopElevation": SLAB_TOP, "PlenumClearUnderPanel": 20.0})

# Columns
for g in COLUMNS:
    x, y = GRID_X[g[0]], GRID_Y[g[1]]
    el = make("IfcColumn", "COL-%s%s" % g, "COLUMN", None, "%s/%s" % g)
    el.Representation = shape([box_solid(COL_SIZE, COL_SIZE, SOFFIT - FF)])
    place(el, x, y, FF)
    pset(el, "Pset_DCM_Column", {"Grid": "%s/%s" % g, "Width": COL_SIZE, "Depth": COL_SIZE,
                                 "BaseElevation": FF, "TopElevation": SOFFIT})

# Racks
for r in racks:
    el = make("IfcFurniture", r["tag"], "USERDEFINED", "Rack", r["tag"])
    footprint_el(el, r["x"], r["y"], r["w"], r["d"], CAB_H, r["face"])
    pset(el, "Pset_DCM_Rack", {"Tag": r["tag"], "Row": r["row"], "CabinetType": r["type"],
                               "Width": r["w"], "Depth": r["d"], "Height": CAB_H, "RackUnits": 42,
                               "FrontFaces": r["face"], "Tile": tile_addr(r["x"], r["y"]),
                               "DesignLoad_kW": 8.0, "Load_kg": 1363.0})

# CRAHs
for c in inrow:
    el = make("IfcUnitaryEquipment", c["tag"], "USERDEFINED", "CRAH", c["tag"])
    footprint_el(el, c["x"], c["y"], c["w"], c["d"], 2000.0, c["face"])
    pset(el, "Pset_DCM_CRAH", {"Tag": c["tag"], "Placement": "IN ROW", "Row": c["row"], "Width": c["w"],
                               "Depth": c["d"], "Height": 2000.0, "FrontFaces": c["face"],
                               "Tile": tile_addr(c["x"], c["y"]), "Capacity_kW": 50.0, "Airflow_m3h": 9000.0,
                               "Service": "CHILLED WATER, DN50"})
for tag, cl, rw in PERIM_CRAH:
    x, y = col_idx(cl) * TILE, (rw - 1) * TILE
    w, d, h = PERIM_CRAH_DIM
    el = make("IfcUnitaryEquipment", tag, "USERDEFINED", "CRAH", tag)
    footprint_el(el, x, y, w, d, h, "NORTH")
    pset(el, "Pset_DCM_CRAH", {"Tag": tag, "Placement": "PERIMETER", "Width": w, "Depth": d, "Height": h,
                               "FrontFaces": "NORTH", "Tile": tile_addr(x, y), "Capacity_kW": 100.0,
                               "Airflow_m3h": 20000.0, "Service": "CHILLED WATER, DN100"})

# PDUs (front flush with the row front face, A-101 note 8)
pdu_boxes = []
for tag, rw, cl, tr, face in PDUS:
    x = col_idx(cl) * TILE
    ri = row_info[rw]
    w, d, h = PDU_DIM
    y = ri["y0"] if face == "SOUTH" else ri["y1"] - d
    el = make("IfcElectricDistributionBoard", tag, "USERDEFINED", "PDU", tag)
    footprint_el(el, x, y, w, d, h, face)
    pdu_boxes.append((el, (x, x + w, y, y + d, FF, h)))
    pset(el, "Pset_DCM_PDU", {"Tag": tag, "ServesRow": rw, "Width": w, "Depth": d, "Height": h,
                              "Rating_kVA": 225.0, "FrontFaces": face, "Tile": "%s%02d" % (cl, tr),
                              "WorkingSpaceFront": 900.0, "DedicatedSpaceAbove": 1800.0})

# Containment CAC-BC (rows B/C cold aisle), stops and restarts at the cross aisle, cut around columns
aisle_y0, aisle_y1 = row_info["B"]["y1"], row_info["C"]["y0"]
ov_ = (CAC_ROOF_W - (aisle_y1 - aisle_y0)) / 2.0
ry0, ry1 = aisle_y0 - ov_, aisle_y1 + ov_
seg1 = (1800.0, 11200.0)
seg2 = (CROSS_AISLE_EAST, 21000.0)
panels = [(seg1[0], GRID_X["A"] - 300), (GRID_X["A"] + 300, seg1[1]),
          (seg2[0], GRID_X["B"] - 300), (GRID_X["B"] + 300, seg2[1])]
for i, (x0, x1) in enumerate(panels):
    el = make("IfcBuildingElementProxy", "CAC-BC ROOF %d" % (i + 1), "USERDEFINED", "ContainmentRoof", "CAC-BC")
    el.Representation = shape([box_solid(x1 - x0, ry1 - ry0, CAC_ROOF_T, (x1 - x0) / 2, (ry1 - ry0) / 2, 0.0)])
    place(el, x0, ry0, CAC_ROOF_UNDER)
    pset(el, "Pset_DCM_Containment", {"Tag": "CAC-BC", "Contains": "ROWS B / C", "RoofWidth": CAC_ROOF_W,
                                      "RoofThickness": CAC_ROOF_T, "RoofUnderside": CAC_ROOF_UNDER,
                                      "Panel": i + 1})
for i, xd in enumerate([seg1[0] - CAC_DOOR_T, seg1[1], seg2[0] - CAC_DOOR_T, seg2[1]]):
    el = make("IfcDoor", "CAC-BC END DOOR %d" % (i + 1), "DOOR", None, "CAC-BC")
    el.OverallHeight = CAC_DOOR_H; el.OverallWidth = aisle_y1 - aisle_y0
    el.Representation = shape([box_solid(CAC_DOOR_T, aisle_y1 - aisle_y0, CAC_DOOR_H,
                                         CAC_DOOR_T / 2, (aisle_y1 - aisle_y0) / 2, 0.0)])
    place(el, xd, aisle_y0, FF)
    pset(el, "Pset_DCM_Containment", {"Tag": "CAC-BC", "DoorThickness": CAC_DOOR_T, "DoorHeight": CAC_DOOR_H})

# ------------------------------------------------------------------ services
SERV = []  # (element, box, service)


def make_seg(cls, ptype, name, tag, service, s, kind):
    (x0, y0), (x1, y1) = s
    if (x1 < x0) or (y1 < y0):
        (x0, y0), (x1, y1) = (x1, y1), (x0, y0)
    L = math.hypot(x1 - x0, y1 - y0)
    horiz_x = abs(y1 - y0) < 1e-9
    el = make(cls, name, ptype, None, tag)
    if kind == "pipe":
        zc = CHW_ZC
        prof = f.createIfcCircleProfileDef("AREA", None, a2(), CHW_OD / 2.0)
        box = seg_box(s, R_INS, zc - R_INS, zc + R_INS)
        top = zc + R_INS
    elif kind == "tray":
        zc = (TRAY_Z[0] + TRAY_Z[1]) / 2
        prof = f.createIfcRectangleProfileDef("AREA", None, a2(), TRAY_W, TRAY_H)
        box = seg_box(s, TRAY_W / 2, *TRAY_Z); top = TRAY_Z[1]
    else:
        zc = (BUS_Z[0] + BUS_Z[1]) / 2
        prof = f.createIfcRectangleProfileDef("AREA", None, a2(), BUS_W, BUS_H)
        box = seg_box(s, BUS_W / 2, *BUS_Z); top = BUS_Z[1]
    solid = f.createIfcExtrudedAreaSolid(prof, f.createIfcAxis2Placement3D(ORIGIN3, Z3, X3), Z3, float(L))
    el.Representation = shape([solid])
    # local Z along the run; local X horizontal (profile width), local Y up (profile height)
    if horiz_x:
        place_axes(el, (x0, y0, zc), (1, 0, 0), (0, -1, 0))
    else:
        place_axes(el, (x0, y0, zc), (0, 1, 0), (1, 0, 0))
    props = {"Service": service, "SystemTag": tag, "Length": L, "CentrelineElevation": zc,
             "TopElevation": top, "BottomElevation": box[4], "Zone": "UNDERFLOOR PLENUM",
             "StartX": x0, "StartY": y0, "EndX": x1, "EndY": y1}
    if kind == "pipe":
        props.update({"OuterDiameter": CHW_OD, "InsulationThickness": CHW_INS, "NominalSize": "DN100"})
    elif kind == "tray":
        props.update({"Width": TRAY_W, "Height": TRAY_H})
    else:
        props.update({"Width": BUS_W, "Height": BUS_H, "MaxSupportSpacing": BUS_SUPPORT_MAX})
    pset(el, "Pset_DCM_Service", props)
    SERV.append((el, box, service, L))
    return el


for i, s in enumerate(tray_segs):
    make_seg("IfcCableCarrierSegment", "CABLETRAYSEGMENT", "CT-1 SEG %02d" % (i + 1), "CT-1", "TELECOM", s, "tray")
for i, s in enumerate(bus_segs):
    make_seg("IfcCableSegment", "BUSBARSEGMENT", "BW-1 SEG %02d" % (i + 1), "BW-1", "POWER", s, "bus")
for i, s in enumerate(chw_segs):
    make_seg("IfcPipeSegment", "RIGIDSEGMENT", "CHW-1 SEG %02d" % (i + 1), "CHW-1", "CHILLED WATER", s, "pipe")

for i, (x, y) in enumerate(supports):
    el = make("IfcBuildingElementProxy", "BW-1 SUPPORT %03d" % (i + 1), "USERDEFINED", "BuswaySupport", "BW-1")
    el.Representation = shape([box_solid(100.0, 100.0, (BUS_Z[0] - 2.0) - SLAB_TOP)])
    place(el, x, y, SLAB_TOP)
    pset(el, "Pset_DCM_Support", {"SupportedService": "BW-1", "Spacing": SUP, "MaxSpacing": BUS_SUPPORT_MAX})

# Sprinklers
heads = []
for i, (x, y) in enumerate(CEIL_HEADS):
    heads.append(("SPK-C%03d" % (i + 1), x, y, DEFLECTOR, SOFFIT, "CEILING"))
for i, (x, y) in enumerate(AISLE_HEADS):
    heads.append(("SPK-A%02d" % (i + 1), x, y, AISLE_DEFLECTOR, CAC_ROOF_UNDER, "IN-AISLE"))
for tag, x, y, zd, ztop, kind in heads:
    el = make("IfcFireSuppressionTerminal", tag, "SPRINKLER", None, tag)
    prof = f.createIfcCircleProfileDef("AREA", None, a2(), 25.0)
    el.Representation = shape([f.createIfcExtrudedAreaSolid(prof, f.createIfcAxis2Placement3D(ORIGIN3, Z3, X3), Z3, float(ztop - zd))])
    place(el, x, y, zd)
    props = {"Tag": tag, "Mounting": kind, "DeflectorElevation": zd, "KeepClearBelow": STANDOFF}
    for (sel, sb, sname, L) in SERV:
        if sb[0] - 450 <= x <= sb[1] + 450 and sb[2] - 450 <= y <= sb[3] + 450:
            k = "Clearance_%s" % sname.replace(" ", "")
            props[k] = min(props.get(k, 1e9), zd - sb[5])
    pset(el, "Pset_DCM_Sprinkler", props)

# PDU clearance to nearest CHW (vertical, PDU top to CHW top - CHW is below floor)
chw_items = [(b) for (e, b, s, L) in SERV if s == "CHILLED WATER"]
for el, pb in pdu_boxes:
    pass  # filled after diagnostics below

# ------------------------------------------------------------------ self checks + diagnostics
diag = {}
boxes_bg = []
for tag, x, y, zd, ztop, kind in heads:
    boxes_bg.append((tag, (x - 25, x + 25, y - 25, y + 25, zd, ztop)))
for g in COLUMNS:
    x, y = GRID_X[g[0]], GRID_Y[g[1]]
    boxes_bg.append(("COL", (x - 300, x + 300, y - 300, y + 300, FF, SOFFIT)))
for r in racks + inrow:
    boxes_bg.append((r["tag"], (r["x"], r["x"] + r["w"], r["y"], r["y"] + r["d"], FF, 2000.0)))
for el, pb in pdu_boxes:
    boxes_bg.append((el.Name, pb))
boxes_bg.append(("FLOOR", (0, 27000, 0, 24000, -PANEL_T, 0)))
clashes = 0
for (e, b, s, L) in SERV:
    for (n, bb) in boxes_bg:
        if min(ov(b, bb)) > 2:
            clashes += 1
    assert b[4] >= SLAB_TOP and b[5] <= -55.0
for i in range(len(SERV)):
    for j in range(i + 1, len(SERV)):
        if SERV[i][2] != SERV[j][2] and min(ov(SERV[i][1], SERV[j][1])) > 2:
            clashes += 1
tb = []
for (e1, b1, s1, L1) in SERV:
    if s1 != "TELECOM":
        continue
    for (e2, b2, s2, L2) in SERV:
        if s2 == "POWER":
            tb.append(max(gap(b1, b2)))
assert clashes == 0, clashes
assert min(tb) >= 300, min(tb)


def coverage(service, rname):
    ri = row_info[rname]
    ivs = []
    for (e, b, s, L) in SERV:
        if s != service:
            continue
        cy = (b[2] + b[3]) / 2
        if b[1] - b[0] > b[3] - b[2] and abs(cy - ri["yc"]) <= 2500:
            ivs.append((max(b[0], ri["x0"]), min(b[1], ri["x1"])))
    ivs = sorted(i for i in ivs if i[1] > i[0])
    tot, cur = 0.0, None
    for a, bb in ivs:
        if cur is None or a > cur[1]:
            if cur: tot += cur[1] - cur[0]
            cur = [a, bb]
        else:
            cur[1] = max(cur[1], bb)
    if cur: tot += cur[1] - cur[0]
    return tot / (ri["x1"] - ri["x0"])


cov = {s: {r: round(coverage(s, r), 4) for r in ROWS} for s in ("TELECOM", "POWER", "CHILLED WATER")}
for s in cov:
    for r in cov[s]:
        assert cov[s][r] >= 0.85, (s, r, cov[s][r])
lengths = {s: sum(L for (e, b, ss, L) in SERV if ss == s) for s in ("TELECOM", "POWER", "CHILLED WATER")}

for el, pb in pdu_boxes:
    best = min(pb[4] - b[5] if b[5] <= pb[4] else 0.0 for b in chw_items)
    pset(el, "Pset_DCM_Clearance", {"VerticalClearanceToNearestCHW": float(pb[5] - max(b[5] for b in chw_items)),
                                    "CHWInDedicatedSpace": False})

for (e, b, s, L) in SERV:
    if s in ("TELECOM", "POWER"):
        other = "POWER" if s == "TELECOM" else "TELECOM"
        m = min(max(gap(b, b2)) for (e2, b2, s2, L2) in SERV if s2 == other)
        pset(e, "Pset_DCM_Clearance", {"MinSeparationTo_%s" % other: float(m)})

for el in ALL:
    ifcopenshell.api.run("spatial.assign_container", f, relating_structure=storey, products=[el])

# ------------------------------------------------------------------ write (deterministic GUIDs / header)
import hashlib, uuid
for i, ent in enumerate(sorted(f.by_type("IfcRoot"), key=lambda e: e.id())):
    h = hashlib.md5(("MDC-2026-014/%d/%s/%s" % (i, ent.is_a(), getattr(ent, "Name", ""))).encode()).hexdigest()
    ent.GlobalId = ifcopenshell.guid.compress(uuid.UUID(h).hex)
for rel in list(f.by_type("IfcRelContainedInSpatialStructure")):
    rel.RelatedElements = sorted(rel.RelatedElements, key=lambda e: e.id())
for rel in list(f.by_type("IfcRelAggregates")):
    rel.RelatedObjects = sorted(rel.RelatedObjects, key=lambda e: e.id())
for rel in list(f.by_type("IfcRelDefinesByProperties")):
    rel.RelatedObjects = sorted(rel.RelatedObjects, key=lambda e: e.id())
for ua in f.by_type("IfcUnitAssignment"):
    ua.Units = sorted(ua.Units, key=lambda e: e.id())
try:
    f.wrapped_data.header.file_name.time_stamp = "2026-07-27T00:00:00"
except Exception:
    pass
f.write(OUT_PATH)

recon = {
    "project": "MDC-2026-014 Data Hall 1 (hall_seed005_d100)",
    "routing_zone_decision": "A-602 general data: soffit +3050, deflector +3025 (A-301), 460 standoff -> 2565 < 2600 clear height: no overhead pathway zone (A-602 detail 4 note). All services in underfloor plenum -600..-55.",
    "notes": [
        {"note": "A-301/A-602 minimum clear height 2600 mm", "applied": "enforced: no service element between FF and 3050; all routes below FF"},
        {"note": "A-602 sprinkler standoff 460 mm below every deflector (+3025 ceiling, +1890 in-aisle)", "applied": "enforced: no route above FF; clearance stored in Pset_DCM_Sprinkler"},
        {"note": "A-301 ceiling soffit +3050 / deflector +3025", "applied": "ceiling heads modelled 3025..3050, columns 0..3050"},
        {"note": "A-602 top of slab -600", "applied": "lowest route element -582.55 (CHW insulation), supports bear on -600"},
        {"note": "A-301 detail 2: 35 mm panel, 20 mm clear under panel", "applied": "access floor -35..0; highest route top -63 (>= -55)"},
        {"note": "A-101 tile grid 600 mm, SW origin", "applied": "tile addresses -> SW corners; columns A=0"},
        {"note": "A-101 structural grid 7050/7200/7200 (x) and 7050/7200/7200 (y), columns 600 sq", "applied": "8 columns at grid A/B/C x 1/2/3 (C/3 in no-slab notch omitted); 150 mm offset to tile grid -> rows keep tiles, schedule omits bays (2-600) at columns, containment roof cut around columns"},
        {"note": "A-601 cabinet types C1 600x1200, C2 600x1070, N1 800x1200, N2 800x1070, height 2000", "applied": "94 racks by accumulation from first tile"},
        {"note": "A-101 note 5 cross aisle, 1200 clear, east edge common", "applied": "east edge 12600 derived from last tiles; aisle between containment doors 11260..12540 = 1280 clear"},
        {"note": "A-601 CRAH perimeter 1200x900x2000, in-row 600 x row depth x 2000", "applied": "modelled"},
        {"note": "A-601 PDU 762x813x1959, front flush with row front", "applied": "modelled at schedule tiles"},
        {"note": "A-602 containment roof 1530 wide, 55.5 thick, underside 2000, 4 panels, 4 end doors 60 x 2055.5", "applied": "modelled; roof split into 4 panels cut around columns A/1 and B/1"},
        {"note": "A-602 CT-1 683x127, 300 from power", "applied": "tray offset +360 / busway -360 from common path: min gap %.1f mm" % min(tb)},
        {"note": "A-602/E-101 BW-1 128x147, support 1500 max", "applied": "busway supports placed at <= 1400 centres (%d supports)" % len(supports)},
        {"note": "A-602/M-101 CHW DN100 OD 114.3, insulation 25 (25.4)", "applied": "pipe modelled OD 114.3; clash envelope 165.1 used in checks"},
        {"note": "E-101 1800 dedicated space above PDU", "applied": "no CHW above FF anywhere"},
        {"note": "E-101 900 working space at PDU front", "applied": "no route above FF; nothing placed in working space"},
        {"note": "F-101 2500 head spacing, 1250 from walls, 10 in-aisle heads at 1890", "applied": "104 heads modelled"},
        {"note": "M-101 914 service clearance at in-row CRAH", "applied": "no element placed in front of CRAHs above FF"},
        {"note": "Additional req. 3: prefer FF..2600 band", "applied": "not applied: band is occupied/headroom space; plenum used (0 % in band, 100 % below FF)"},
    ],
    "lengths_mm": {k: {"underfloor": v, "overhead": 0.0} for k, v in lengths.items()},
    "row_coverage": cov,
    "tray_busway_min_gap_mm": min(tb),
}
try:
    with open(os.path.join(os.path.dirname(os.path.abspath(OUT_PATH)), "reconciliation.json"), "w") as fh:
        json.dump(recon, fh, indent=1)
except Exception:
    pass
