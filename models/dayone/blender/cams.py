"""Camera marks for every room (contracts §3 kind "cam"): at least a wide, a reverse wide and two singles per main
room, plus an insert for every sign and insert prop. Three.js coordinates; fov = vertical degrees.

Two forms:
  dict(p=(x, y, z), look=(x, y, z), fov=..)                      a placed camera
  dict(target="<object>", dist=.., elev=.., az=.., fov=..)        an insert aimed at an object (resolved in Blender by
                                                                  marks.py from the object's world position): the
                                                                  camera sits `dist` m from the target, `elev` degrees
                                                                  above it, on the side `az` (0 = +z, 90 = +x)
Optional: walls_hidden (wall slabs the camera sees through: a camera standing in a doorway or outside a wall),
show / hide (dyns to reveal or hide for the framing), dyn {name: opening deg (x open_sign about the dyn's axis)}, lights {name: level}, note.
marks.py checks every camera against the dressed geometry and writes the result next to it in marks.json.
"""

CAMS = {
    # ---------------------------------------------------------------- hallway
    "hallway.cam": dict(p=(5.45, 1.3, -2.85), look=(0.8, 0.62, -2.45), fov=40, note="the opening wide, from the living through the opening"),
    "hallway.cam_rev": dict(p=(0.55, 1.6, -5.55), look=(1.7, 1.0, -0.4), fov=55, note="from the north-west corner toward the front door"),
    "hallway.cam_jen": dict(p=(2.7, 1.5, -2.7), look=(1.2, 1.45, -0.55), fov=34, note="single: Jen by the front door"),
    "hallway.cam_ben": dict(p=(2.1, 0.95, -1.7), look=(0.7, 0.35, -3.2), fov=40, note="single: Ben on the floor under the hole"),
    "hallway.cam_patch": dict(p=(1.7, 1.5, -2.3), look=(0.0, 1.2, -3.3), fov=40, note="Ben facing the hole"),
    "hallway.cam_hole": dict(p=(0.66, 1.36, -2.72), look=(0.0, 1.18, -3.3), fov=30, note="insert: the hole (and later the patch)"),
    "hallway.cam_window": dict(p=(3.1, 1.6, -0.95), look=(3.1, 1.55, 0.0), fov=30, note="the dark window: Ben's reflection ECU"),
    # ---------------------------------------------------------------- kitchen + living (one open-plan room)
    "kitchen.cam": dict(p=(11.1, 1.65, -1.25), look=(7.0, 1.1, -9.5), fov=52, note="living -> kitchen wide"),
    "kitchen.cam_rev": dict(p=(10.9, 1.6, -10.4), look=(6.6, 0.9, -6.4), fov=52, note="from the back door corner toward the living"),
    "kitchen.cam_side": dict(p=(9.7, 1.45, -6.9), look=(5.2, 1.15, -9.1), fov=46, note="the fridge and side counter"),
    "kitchen.cam_table": dict(p=(9.6, 1.3, -6.7), look=(7.7, 0.95, -8.3), fov=40, note="single/two-shot at the table"),
    "kitchen.cam_living": dict(p=(10.5, 1.55, -5.05), look=(7.6, 0.95, -0.6), fov=42, note="the living: couch, big window"),
    "kitchen.cam_sink": dict(target="kit.sink", dist=0.75, elev=48, az=0, fov=36, note="insert: dirty dishes"),
    "kitchen.cam_calendar": dict(target="dyn_calendar_day1", dist=0.62, elev=4, az=0, fov=34, note="insert: the sober calendar (day pages)"),
    "kitchen.cam_notice": dict(target="dyn_notice", dist=0.5, elev=62, az=90, fov=34, note="insert: the bank notice"),
    "kitchen.cam_leaflet": dict(target="dyn_leaflet", dist=0.45, elev=62, az=90, fov=32, note="insert: the clinic leaflet"),
    "kitchen.cam_cereal": dict(target="kit.cereal1", dist=0.9, elev=6, az=90, fov=34, note="insert: the cereal shelf (bottles behind)"),
    "kitchen.cam_letter": dict(target="dyn_letter", dist=0.5, elev=62, az=0, fov=34, note="insert: the Child Services letter"),
    "kitchen.cam_pills": dict(target="dyn_pill_bottle", dist=0.45, elev=35, az=90, fov=30, note="insert: the pill bottle"),
    # ---------------------------------------------------------------- Rosie's room
    "rosie_room.cam": dict(p=(1.15, 1.45, -6.45), look=(-0.4, 0.75, -9.9), fov=58, note="wide from the door"),
    "rosie_room.cam_rev": dict(p=(-1.85, 1.5, -9.95), look=(1.6, 0.75, -7.4), fov=58, note="reverse: from the desk toward the door"),
    "rosie_room.cam_bed": dict(p=(-0.25, 1.2, -9.0), look=(1.2, 0.7, -10.2), fov=42, note="single at the bed"),
    "rosie_room.cam_door": dict(p=(0.3, 1.35, -10.2), look=(0.9, 1.25, -6.4), fov=45, note="the door from the bed"),
    "rosie_room.cam_suitcase": dict(target="dyn_suitcase", dist=0.95, elev=28, az=-90, fov=40, show=["closet_door"], dyn={"closet_door": 95},
                                    note="insert: the suitcase in the open closet"),
    "rosie_room.cam_toy": dict(target="dyn_toy_truck", dist=0.6, elev=35, az=-30, fov=38, note="insert: the toy truck + the loose wheel"),
    # ---------------------------------------------------------------- bathroom
    "bathroom.cam": dict(p=(3.75, 1.55, -6.45), look=(3.45, 1.05, -10.6), fov=58, note="wide from the door"),
    "bathroom.cam_mirror": dict(p=(3.75, 1.65, -9.35), look=(3.6, 1.55, -11.0), fov=40, note="over the shoulder into the mirror"),
    "bathroom.cam_rev": dict(p=(3.95, 1.6, -10.45), look=(3.6, 1.2, -6.2), fov=62, note="reverse toward the door"),
    "bathroom.cam_tub": dict(p=(4.25, 1.4, -6.9), look=(2.95, 0.6, -8.8), fov=50, note="the tub corner"),
    # ---------------------------------------------------------------- garage
    "garage.cam": dict(p=(13.0, 1.6, -0.6), look=(14.6, 1.1, -6.2), fov=55, note="wide from inside the roll-up door"),
    "garage.cam_rev": dict(p=(12.4, 1.65, -8.3), look=(15.2, 1.0, -0.8), fov=58, note="reverse from the side door toward the roll-up door"),
    "garage.cam_bench": dict(p=(14.35, 1.5, -3.5), look=(12.2, 1.1, -5.6), fov=45, note="the bench and the tool wall"),
    "garage.cam_truck": dict(p=(13.9, 1.4, -0.5), look=(16.1, 1.1, -1.85), fov=45, note="the truck's front"),
    "garage.cam_engine": dict(p=(16.1, 2.05, -1.05), look=(16.1, 0.95, -2.9), fov=45, hide=["tarp"], dyn={"truck_hood": 55},
                              note="insert: the tow truck's engine (hood open)"),
    "garage.cam_sign": dict(target="dyn_sign_floor", dist=1.6, elev=58, az=90, fov=45, note="insert: the HALE AUTO sign face-down"),
    "garage.cam_tools": dict(p=(13.4, 1.55, -5.0), look=(11.76, 1.6, -5.1), fov=50, note="insert: the tool wall"),
    "garage.cam_photo": dict(target="gar.photo", dist=0.45, elev=5, az=90, fov=28, note="insert: the old photo of the garage"),
    "garage.cam_rosie_tools": dict(target="dyn_wrench", dist=0.6, elev=40, az=60, fov=36, note="insert: Rosie's purple wrench"),
    # ---------------------------------------------------------------- driveway
    "driveway.cam": dict(p=(12.6, 1.55, 11.6), look=(15.2, 1.5, 1.0), fov=50, note="from the street: garage, sign mount, cars"),
    "driveway.cam_rev": dict(p=(15.0, 1.6, 0.9), look=(14.0, 1.0, 10.0), fov=55, note="from the garage door toward the street"),
    "driveway.cam_gloria": dict(p=(11.4, 1.45, 2.8), look=(13.3, 1.0, 4.7), fov=42, note="Gloria's car, Ben at its nose"),
    "driveway.cam_jen": dict(p=(18.9, 1.45, 2.4), look=(16.75, 1.0, 4.0), fov=42, note="Jen's car"),
    "driveway.cam_sign_lit": dict(p=(15.05, 1.6, 6.2), look=(15.05, 3.9, 0.5), fov=34, show=["sign_wall"], lights={"sign_glow": 1.0},
                                  note="insert: the lit HALE AUTO sign"),
    "driveway.cam_car_engine": dict(p=(13.3, 1.85, 2.55), look=(13.3, 0.75, 4.35), fov=45, dyn={"gloria_car_hood": 55},
                                    note="insert: Gloria's engine (hood open)"),
    "driveway.cam_jen_engine": dict(p=(16.75, 1.8, 1.7), look=(16.75, 0.72, 3.4), fov=45, dyn={"jen_car_hood": 55},
                                    note="insert: Jen's engine (hood open)"),
    "driveway.cam_number": dict(p=(2.3, 1.2, 8.75), look=(2.3, 1.08, 9.85), fov=30, note="insert: the house number on the mailbox"),
    # ---------------------------------------------------------------- diner
    "diner.cam": dict(p=(205.2, 1.6, -3.0), look=(198.0, 1.0, 1.2), fov=55, note="wide from the counter end"),
    "diner.cam_rev": dict(p=(200.0, 1.6, 1.4), look=(200.0, 1.45, -6.0), fov=60, note="reverse: counter, menu, GLORIA'S DINER"),
    "diner.cam_booth": dict(p=(197.75, 1.2, 0.15), look=(199.5, 0.85, 1.6), fov=48, note="the family's booth (Jen + Rosie side)"),
    "diner.cam_booth_rev": dict(p=(200.0, 1.2, 0.2), look=(198.3, 0.85, 1.5), fov=48, note="the family's booth (Ben's side)"),
    "diner.cam_counter": dict(p=(201.6, 1.5, -2.2), look=(200.2, 1.3, -5.0), fov=45, note="Gloria behind the counter"),
    "diner.cam_mug": dict(target="dyn_mug_ben", dist=0.4, elev=35, az=-60, fov=30, note="insert: Ben's coffee, not beer"),
    "diner.cam_pancakes": dict(target="dyn_pancakes", dist=0.45, elev=40, az=-120, fov=32, note="insert: Rosie's giant pancake"),
    "diner.cam_menu": dict(p=(203.8, 1.7, -3.0), look=(203.8, 2.25, -6.0), fov=40, note="insert: the menu board"),
}
