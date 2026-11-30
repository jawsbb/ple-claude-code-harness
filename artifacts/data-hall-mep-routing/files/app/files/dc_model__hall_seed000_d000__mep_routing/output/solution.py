"""Data hall hall_seed000_d000 - coordinated MEP model (IFC4, mm units).

All data below were read off drawing sheets A-101, A-301, A-601, A-602,
M-101, E-101, F-101 and baked in as literals.  Services are routed in the
under-floor plenum (A-301 note 3 / A-602 pathway schedule: 'OVERHEAD OR
PLENUM'), on three separate tiers so they can never cross each other.
"""
import sys, os, json, math
import ifcopenshell
import ifcopenshell.api
import ifcopenshell.guid
import ifcopenshell.api.project

OUT_PATH = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "model.ifc")

TILE = 600.0
ROOM_X, ROOM_Y = 27000.0, 21000.0
SLAB_TOP = -900.0
FLOOR_THK = 35.0
SOFFIT = 3600.0
DEFLECTOR = 3575.0
CAB_H = 2000.0


def col_index(letters):
    # tile columns: A..Z = 0..25, AA.. = 26..  (A-101 note 3 / A-601 note 5)
    if len(letters) == 1:
        return ord(letters) - 65
    return 26 * (ord(letters[0]) - 64) + (ord(letters[1]) - 65)


def tile_xy(addr):
    i = 0
    while addr[i].isalpha():
        i += 1
    return col_index(addr[:i]) * TILE, (int(addr[i:]) - 1) * TILE


# ---------------- A-601 cabinet schedule ----------------
ROWS = {
    # row: (first tile, last tile, facing, bay sequence)
    "A": ("D05", "AF05", "SOUTH", "4C1 CU 3C1 N1 3C1 CU CA 6C1 SP CU 5C1"),
    "B": ("D10", "AG10", "NORTH", "4C1 CU 5C1 2N1 CU CA 7C1 SP CU 5C1"),
    "C": ("D14", "AF14", "SOUTH", "3C1 CU 6C1 2X600 CU CA N1 4C1 CU SP C1 2X600 3C1"),
    "D": ("D19", "AG19", "NORTH", "4C1 CU 3C1 2N1 2C1 CU CA 7C1 SP CU 5C1"),
    "E": ("D23", "AF23", "SOUTH", "4C1 CU 5C1 N1 C1 CU CA 6C1 SP CU 5C1"),
    "F": ("D28", "AG28", "NORTH", "4C1 CU 5C1 2X600 CU CA 2N1 5C1 SP X600 CU 4C1"),
}
WIDTH = {"C1": 600.0, "N1": 800.0, "CU": 600.0, "SP": 600.0, "X600": 600.0, "X800": 800.0}
DEPTH = 1200.0
CA_EAST = 11400.0


def expand(seq):
    out = []
    for tok in seq.split():
        n = 1
        j = 0
        while j < len(tok) and tok[j].isdigit() and not tok.startswith("X"):
            j += 1
        if j > 0 and tok[j:] in WIDTH:
            n = int(tok[:j]); tok = tok[j:]
        out += [tok] * n
    return out


racks, inrow_crah, row_info = [], [], {}
for row, (ft, lt, facing, seq) in ROWS.items():
    x0, y0 = tile_xy(ft)
    xl, _ = tile_xy(lt)
    xend = xl + TILE
    bays = expand(seq)
    ci = bays.index("CA")
    west, east = bays[:ci], bays[ci + 1:]
    placed = []
    x = x0
    for b in west:
        placed.append((b, x)); x += WIDTH[b]
    ca_w = x
    # A-101 note 5: cross-aisle east edge common to every row (11400, consistent with
    # every row's LAST TILE holding the SW corner of its last cabinet)
    x = CA_EAST
    ca_e = x
    for b in east:
        placed.append((b, x)); x += WIDTH[b]
    rn = cn = 0
    for b, bx in placed:
        if b in ("C1", "N1"):
            rn += 1
            racks.append(dict(tag="RACK-%s%02d" % (row, rn), row=row, type=b, x=bx, y=y0, w=WIDTH[b], facing=facing))
        elif b == "CU":
            cn += 1
            inrow_crah.append(dict(tag="CRAH-%s%02d" % (row, cn), row=row, x=bx, y=y0, w=600.0, facing=facing))
    assert xl <= placed[-1][1] < xl + TILE, (row, placed[-1])
    row_info[row] = dict(x0=x0, x1=x, y0=y0, yc=y0 + DEPTH / 2, ca_w=ca_w, ca_e=ca_e, facing=facing, n=rn)

# Perimeter CRAH (A-601 CRAH schedule, 1200 x 900, north facing)
perim_crah = [dict(tag="CRAH-%02d" % (i + 1), x=tile_xy(t)[0], y=tile_xy(t)[1]) for i, t in enumerate(["B01", "P01", "AC01", "AQ01"])]

# PDU schedule (A-601): 762 x 813 x 1959
PDUS = [("PDU-01", "A", "AJ05", "SOUTH"), ("PDU-02", "B", "AK10", "NORTH"), ("PDU-03", "C", "AJ14", "SOUTH"),
        ("PDU-04", "D", "AK19", "NORTH"), ("PDU-05", "E", "AJ23", "SOUTH"), ("PDU-06", "F", "AK28", "NORTH")]

# Structural grid A/B/C x 1/2 (A-101) 8400 module; columns 600 sq, FF..soffit
COLS = [(gx, gy) for gy in (8400.0, 16800.0) for gx in (8400.0, 16800.0, 25200.0)]
COL_SZ = 600.0

# Sprinklers (F-101): 63 ceiling heads on 3000 grid offset 1500; 2 relocated off columns
ceiling_heads = []
for j in range(7):
    for i in range(9):
        x, y = 1500.0 + 3000 * i, 1500.0 + 3000 * j
        if (x, y) == (16500.0, 16500.0):
            x = 16440.0
        if (x, y) == (25500.0, 16500.0):
            x = 25560.0
        ceiling_heads.append((x, y, DEFLECTOR))
AISLE_X = [2300.0, 4750.0, 7200.0, 9650.0, 11900.0, 14350.0, 16800.0, 19300.0]
inaisle_heads = [(x, y, 1890.0) for y in (7200.0, 12600.0) for x in AISLE_X]

# ---------------- sanity checks (racks vs columns) ----------------
for r in racks + inrow_crah:
    for cx, cy in COLS:
        assert not (r["x"] < cx + 300 and r["x"] + r["w"] > cx - 300 and r["y"] < cy + 300 and r["y"] + DEPTH > cy - 300), r

# ---------------- routing (under-floor plenum) ----------------
# tiers (bottom, top) relative to FF; slab top -900, panel underside -35, 20 mm min below panel
TRAY_W, TRAY_H = 683.0, 127.0
BUS_W, BUS_H = 128.0, 147.0
PIPE_OD, INS = 114.3, 25.4
TRAY_Z0 = -890.0                    # tray -890..-763
BUS_Z0 = -450.0                     # busway -450..-303 (313 clear above tray)
PIPE_ZC = -190.0                    # pipe insulated -272.55..-107.45
ENTRY_Y = 9900.0                    # M-101 / E-101 entries on west wall at 9900
TRAY_DY, BUS_DY, PIPE_DY = -800.0, 600.0, 1000.0
TRAY_X, BUS_X, PIPE_X = 600.0, 1000.0, 1400.0

COVER = 0.85
segments = []  # (service, (x0,y0,z), (x1,y1,z), label)


def run_service(name, trunk_x, dy, zc, extra_south=None):
    ys = [row_info[r]["yc"] + dy for r in ROWS]
    lo, hi = min(ys + [ENTRY_Y]), max(ys + [ENTRY_Y])
    if extra_south is not None:
        lo = min(lo, extra_south)
    segments.append((name, (0.0, ENTRY_Y, zc), (trunk_x, ENTRY_Y, zc), "Entry"))
    # split trunk at every branch / entry node so each joint is a segment end
    nodes = sorted(set(ys + [ENTRY_Y, lo, hi]))
    for a, b in zip(nodes[:-1], nodes[1:]):
        segments.append((name, (trunk_x, a, zc), (trunk_x, b, zc), "Trunk"))
    for r in ROWS:
        ri = row_info[r]
        # branch covers 85 % of the row length from its west end (>= 80 % rule), and always
        # passes every in-row CRAH of the row (CHW must be within 2500 of each CRAH)
        xe = ri["x0"] + COVER * (ri["x1"] - ri["x0"])
        xe = max([xe] + [c["x"] + 300.0 for c in inrow_crah if c["row"] == r])
        segments.append((name, (trunk_x, ri["yc"] + dy, zc), (xe, ri["yc"] + dy, zc), "Row %s" % r))


tray_zc = TRAY_Z0 + TRAY_H / 2
bus_zc = BUS_Z0 + BUS_H / 2
run_service("TRAY", TRAY_X, TRAY_DY, tray_zc)
run_service("BUSWAY", BUS_X, BUS_DY, bus_zc)
PERIM_Y = 1200.0
run_service("CHW", PIPE_X, PIPE_DY, PIPE_ZC, extra_south=PERIM_Y)
segments.append(("CHW", (PIPE_X, PERIM_Y, PIPE_ZC), (25000.0, PERIM_Y, PIPE_ZC), "Perimeter CRAH header"))

# ---------------- IFC ----------------
f = ifcopenshell.api.project.create_file(version="IFC4")
project = ifcopenshell.api.run("root.create_entity", f, ifc_class="IfcProject", name="MDC-2026-014 Data Hall 1")
lu = ifcopenshell.api.run("unit.add_si_unit", f, unit_type="LENGTHUNIT", prefix="MILLI")
au = ifcopenshell.api.run("unit.add_si_unit", f, unit_type="AREAUNIT")
vu = ifcopenshell.api.run("unit.add_si_unit", f, unit_type="VOLUMEUNIT")
f.createIfcUnitAssignment([lu, au, vu])
project.UnitsInContext = f.by_type("IfcUnitAssignment")[0]
model = ifcopenshell.api.run("context.add_context", f, context_type="Model")
body = ifcopenshell.api.run("context.add_context", f, context_type="Model", context_identifier="Body", target_view="MODEL_VIEW", parent=model)
site = ifcopenshell.api.run("root.create_entity", f, ifc_class="IfcSite", name="Site")
bldg = ifcopenshell.api.run("root.create_entity", f, ifc_class="IfcBuilding", name="Meridian Data Center")
storey = ifcopenshell.api.run("root.create_entity", f, ifc_class="IfcBuildingStorey", name="Data Hall 1")
storey.Elevation = 0.0
ifcopenshell.api.run("aggregate.assign_object", f, relating_object=project, products=[site])
ifcopenshell.api.run("aggregate.assign_object", f, relating_object=site, products=[bldg])
ifcopenshell.api.run("aggregate.assign_object", f, relating_object=bldg, products=[storey])


def P3(x, y, z):
    return f.createIfcCartesianPoint((float(x), float(y), float(z)))


def D3(x, y, z):
    return f.createIfcDirection((float(x), float(y), float(z)))


def ax3(o, z=None, x=None):
    return f.createIfcAxis2Placement3D(P3(*o), D3(*z) if z else None, D3(*x) if x else None)


for e in (site, bldg, storey):
    e.ObjectPlacement = f.createIfcLocalPlacement(None, ax3((0, 0, 0)))
STOREY_PL = storey.ObjectPlacement


def rect(xd, yd):
    return f.createIfcRectangleProfileDef("AREA", None, f.createIfcAxis2Placement2D(f.createIfcCartesianPoint((0.0, 0.0)), None), float(xd), float(yd))


def circ(r):
    return f.createIfcCircleProfileDef("AREA", None, f.createIfcAxis2Placement2D(f.createIfcCartesianPoint((0.0, 0.0)), None), float(r))


def shape(solids):
    rep = f.createIfcShapeRepresentation(body, "Body", "SweptSolid", solids)
    return f.createIfcProductDefinitionShape(None, None, [rep])


def make(cls, name, placement_axis, solids, ptype=None, otype=None, desc=None):
    kw = {}
    el = f.create_entity(cls, GlobalId=ifcopenshell.guid.new(), Name=name, Description=desc)
    if otype is not None:
        el.ObjectType = otype
    if ptype is not None and hasattr(el, "PredefinedType"):
        el.PredefinedType = ptype
    el.ObjectPlacement = f.createIfcLocalPlacement(STOREY_PL, placement_axis)
    el.Representation = shape(solids)
    contained.append(el)
    return el


contained = []


def pset(el, name, props):
    ps = ifcopenshell.api.run("pset.add_pset", f, product=el, name=name)
    ifcopenshell.api.run("pset.edit_pset", f, pset=ps, properties=props)


def box_centered(cx, cy, z0, w, d, h, facing="NORTH"):
    """Box w (x) by d (y) by h, placed at footprint centre, rotated about centre for facing."""
    xdir = {"NORTH": (1, 0, 0), "SOUTH": (-1, 0, 0), "EAST": (0, -1, 0), "WEST": (0, 1, 0)}[facing]
    pl = ax3((cx, cy, z0), (0, 0, 1), xdir)
    solid = f.createIfcExtrudedAreaSolid(rect(w, d), ax3((0, 0, 0)), D3(0, 0, 1), float(h))
    return pl, [solid]


# Access floor (35 mm panel, top at 0)
pl, s = box_centered(ROOM_X / 2, ROOM_Y / 2, -FLOOR_THK, ROOM_X, ROOM_Y, FLOOR_THK)
fl = make("IfcSlab", "Access Floor", pl, s, ptype="FLOOR", otype="AccessFloor")
pset(fl, "Pset_DCM_AccessFloor", {"TileSize": TILE, "PanelThickness": FLOOR_THK, "FinishedFloorElevation": 0.0, "PlenumDepth": 865.0, "StructuralSlabTop": SLAB_TOP})

# Columns FF..soffit
for i, (cx, cy) in enumerate(COLS):
    grid = "ABC"[[8400.0, 16800.0, 25200.0].index(cx)] + "12"[[8400.0, 16800.0].index(cy)]
    pl, s = box_centered(cx, cy, 0.0, COL_SZ, COL_SZ, SOFFIT)
    c = make("IfcColumn", "COL-" + grid, pl, s, ptype="COLUMN", otype="Column")
    pset(c, "Pset_DCM_Column", {"GridRef": grid, "BaseElevation": 0.0, "TopElevation": SOFFIT, "Size": COL_SZ})

# Racks
for r in racks:
    cx, cy = r["x"] + r["w"] / 2, r["y"] + DEPTH / 2
    pl, s = box_centered(cx, cy, 0.0, r["w"], DEPTH, CAB_H, r["facing"])
    e = make("IfcFurniture", r["tag"], pl, s, ptype="USERDEFINED", otype="Rack")
    tile = r["x"], r["y"]
    pset(e, "Pset_DCM_Rack", {"Tag": r["tag"], "Row": r["row"], "CabinetType": r["type"], "Width": r["w"], "Depth": DEPTH,
                             "Height": CAB_H, "RackUnits": 42, "FrontFacing": r["facing"], "DesignLoad_kW": 8.0, "Load_kg": 1363.0,
                             "TileX": r["x"], "TileY": r["y"]})

# CRAH units
for c in inrow_crah:
    pl, s = box_centered(c["x"] + 300, c["y"] + DEPTH / 2, 0.0, 600, DEPTH, 2000.0, c["facing"])
    e = make("IfcUnitaryEquipment", c["tag"], pl, s, ptype="USERDEFINED", otype="CRAH")
    pset(e, "Pset_DCM_CRAH", {"Tag": c["tag"], "Placement": "IN ROW", "Row": c["row"], "CapacityKW": 50.0, "Airflow_m3h": 9000.0,
                             "FrontFacing": c["facing"], "Service": "CHILLED WATER DN50"})
for c in perim_crah:
    pl, s = box_centered(c["x"] + 600, c["y"] + 450, 0.0, 1200, 900, 2000.0, "NORTH")
    e = make("IfcUnitaryEquipment", c["tag"], pl, s, ptype="USERDEFINED", otype="CRAH")
    pset(e, "Pset_DCM_CRAH", {"Tag": c["tag"], "Placement": "PERIMETER", "CapacityKW": 100.0, "Airflow_m3h": 20000.0,
                             "FrontFacing": "NORTH", "Service": "CHILLED WATER DN100"})

# PDUs
for tag, row, t, facing in PDUS:
    x, y = tile_xy(t)
    pl, s = box_centered(x + 381, y + 406.5, 0.0, 762, 813, 1959.0, facing)
    e = make("IfcElectricDistributionBoard", tag, pl, s, ptype="USERDEFINED", otype="PDU")
    pset(e, "Pset_DCM_PDU", {"Tag": tag, "ServesRow": row, "Rating_kVA": 225.0, "FrontFacing": facing, "Height": 1959.0,
                            "WorkingSpace": 900.0, "DedicatedSpaceAbove": 1800.0})

# Containment (A-602): roof 1400 wide x 55.5, underside +2000; doors 60 x 2055.5
CONT = [("CAC-BC", "B", "C"), ("CAC-DE", "D", "E")]
for tag, ra, rb in CONT:
    a, b = row_info[ra], row_info[rb]
    ylo, yhi = min(a["y0"], b["y0"]) + DEPTH, max(a["y0"], b["y0"])
    yc = (ylo + yhi) / 2
    for k, (x0, x1) in enumerate([(max(a["x0"], b["x0"]), min(a["ca_w"], b["ca_w"])), (max(a["ca_e"], b["ca_e"]), min(a["x1"], b["x1"]))]):
        pl, s = box_centered((x0 + x1) / 2, yc, 2000.0, x1 - x0, 1400.0, 55.5)
        e = make("IfcCovering", "%s Roof %d" % (tag, k + 1), pl, s, ptype="ROOFING", otype="Containment Roof")
        pset(e, "Pset_DCM_Containment", {"Tag": tag, "Contains": "ROWS %s / %s" % (ra, rb), "RoofWidth": 1400.0, "RoofThickness": 55.5, "RoofUnderside": 2000.0})
        for dx in (x0 + 30, x1 - 30):
            pl, s = box_centered(dx, yc, 0.0, 60.0, yhi - ylo, 2055.5)
            e = make("IfcDoor", "%s Door" % tag, pl, s, ptype="DOOR", otype="Containment Door")
            e.OverallHeight = 2055.5; e.OverallWidth = yhi - ylo
            pset(e, "Pset_DCM_Containment", {"Tag": tag, "Element": "END DOOR", "Thickness": 60.0, "Height": 2055.5})

# Sprinklers
for i, (x, y, z) in enumerate(ceiling_heads + inaisle_heads):
    kind = "CEILING" if z == DEFLECTOR else "IN-AISLE"
    top = SOFFIT if kind == "CEILING" else 2000.0
    pl = ax3((x, y, z), (0, 0, 1), (1, 0, 0))
    solid = f.createIfcExtrudedAreaSolid(circ(20.0), ax3((0, 0, 0)), D3(0, 0, 1), float(top - z))
    e = make("IfcFireSuppressionTerminal", "SPK-%03d" % (i + 1), pl, [solid], ptype="SPRINKLER", otype="Sprinkler Head")
    pset(e, "Pset_DCM_Sprinkler", {"Type": kind, "DeflectorElevation": z, "ClearBelowDeflector": 460.0, "ClearanceToNearestServiceTop": z - (PIPE_ZC + PIPE_OD / 2 + INS)})

# Routes
SVC = {
    "TRAY": ("IfcCableCarrierSegment", "CABLETRAYSEGMENT", "Cable Tray CT-1", rect, (TRAY_H, TRAY_W)),
    "BUSWAY": ("IfcCableSegment", "BUSBARSEGMENT", "Busway BW-1", rect, (BUS_H, BUS_W)),
    "CHW": ("IfcPipeSegment", "RIGIDSEGMENT", "Chilled Water CHW-1", None, None),
}
systems = {}
for k, nm in (("TRAY", "Telecom"), ("BUSWAY", "Power"), ("CHW", "Chilled Water")):
    systems[k] = ifcopenshell.api.run("system.add_system", f, ifc_class="IfcDistributionSystem")
    systems[k].Name = nm
sys_members = {k: [] for k in SVC}
report_len = {k: 0.0 for k in SVC}
for n, (svc, a, b, label) in enumerate(segments):
    cls, pt, ot, _, dims = SVC[svc]
    d = [b[i] - a[i] for i in range(3)]
    L = math.sqrt(sum(v * v for v in d))
    if L < 1e-6:
        continue
    if any(d[i] < 0 for i in range(3)):
        a, b = b, a
        d = [-v for v in d]
    u = [v / L for v in d]
    pl = ax3(a, tuple(u), (0, 0, 1) if abs(u[2]) < 0.5 else (1, 0, 0))
    if svc == "CHW":
        prof = circ(PIPE_OD / 2)
        h = PIPE_OD + 2 * INS
    else:
        prof = rect(dims[0], dims[1]) if abs(u[2]) < 0.5 else rect(dims[1], dims[0])
        h = dims[0]
    solid = f.createIfcExtrudedAreaSolid(prof, ax3((0, 0, 0)), D3(0, 0, 1), float(L))
    e = make(cls, "%s %s %03d" % (ot, label, n), pl, [solid], ptype=pt, otype="%s %s" % (ot, label))
    zc = a[2]
    report_len[svc] += L
    props = {"Service": svc, "Segment": label, "StartX": a[0], "StartY": a[1], "EndX": b[0], "EndY": b[1],
             "CentrelineElevation": zc, "BottomElevation": zc - h / 2, "TopElevation": zc + h / 2,
             "Zone": "UNDERFLOOR", "Length": L}
    if svc == "CHW":
        props.update({"NominalSize": "DN100", "OuterDiameter": PIPE_OD, "InsulationThickness": INS, "InsulatedDiameter": PIPE_OD + 2 * INS})
    else:
        props.update({"Width": dims[1], "Height": dims[0]})
    pset(e, "Pset_DCM_Route", props)
    sys_members[svc].append(e)
for k, els in sys_members.items():
    ifcopenshell.api.run("system.assign_system", f, products=els, system=systems[k])

f.createIfcRelContainedInSpatialStructure(ifcopenshell.guid.new(), None, "Data Hall 1 contents", None, contained, storey)
# deterministic GlobalIds
import hashlib
for k, ent in enumerate(sorted(f.by_type("IfcRoot"), key=lambda x: x.id())):
    h = hashlib.md5(("hall_seed000_d000-%d" % k).encode()).hexdigest()
    ent.GlobalId = ifcopenshell.guid.compress(h)
f.write(OUT_PATH)

# reconciliation side file
try:
    rec = {
        "lengths_mm": report_len,
        "notes": [
            {"sheet": "A-602 GCD", "item": "Finished floor 0 / slab -900 / soffit +3600 / clear height 2600 / sprinkler standoff 460", "applied": "all services in under-floor plenum between -890 and -107"},
            {"sheet": "A-301 note 3", "item": "under-floor tray top >= 20 mm below panel underside (-35)", "applied": "highest service top -107.45"},
            {"sheet": "E-101 note 6", "item": "300 mm tray/busway separation", "applied": "z gap 313 mm (tray top -763, busway bottom -450)"},
            {"sheet": "E-101 note 7", "item": "1800 mm dedicated space above PDU", "applied": "no CHW above floor"},
            {"sheet": "M-101 note 4", "item": "DN100 OD 114.3 + 25 mm insulation = 165.1 (168.3 per note)", "applied": "clash envelope 165.1 used, 10 mm margin elsewhere"},
            {"sheet": "E-101 note 4", "item": "busway support 1500 max", "applied": "busway rests in plenum; supports not modelled"},
            {"sheet": "A-101 note 5 / A-601", "item": "cross-aisle east edge common at x=11400; west part from first tile, east part from 11400", "applied": "rack positions"},
            {"sheet": "task", "item": "row served along >= 80 %", "applied": "branches run 85 % of each row from its west end (and past every in-row CRAH)"},
            {"sheet": "M-101/E-101", "item": "entries west wall y=9900", "applied": "entry stubs from x=0,y=9900"},
        ],
    }
    with open(os.path.join(os.path.dirname(os.path.abspath(OUT_PATH)), "reconciliation.json"), "w") as fh:
        json.dump(rec, fh, indent=1)
except Exception:
    pass
