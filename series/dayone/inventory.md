# Day One: inventory of everything built

What exists and can be reused. World keeps this current (cast for its part). Kept until the user says the series is discontinued.
Code: `models/dayone/blender/` and `models/dayone/cast/`. Built files: `models/assets/dayone/blender/` (`world.blend`, `tex/`, `signs/`, `post/`).
All names below are the names used in the job files. Exact positions: `marks.json` (marks, cameras, props, lights), `layout.json`, `ground.json`.

**Rebuild:** `py models/dayone/blender/build.py` (~2.5 min, no GPU), then `py models/dayone/blender/marks.py`. Never while a final render runs.

## Set `home` (rigs: night, morning, day, sunset); added in ep. 1
| Room | What is in it | Built in | Movable things |
|---|---|---|---|
| `hallway` 4.6 x 6 m | sprig wallpaper, runner, coat hooks, window, broken frame, the hole in the wall (`hole.py`) | `dress_home.py` | `front_door`, `rosie_door`, `bath_door`, `hole_patch`, `hole_debris`, `bottle_6`, `keys`, `wallet` |
| `kitchen` 6.9 x 11 m (open plan with the living area) | counters, sink, stove, hood, fridge with the sober calendar, table, pendant; couch, recliner, TV, rug, floor lamp, laundry, pizza box | `dress_kitchen.py`, `dress_home.py` | `back_door`, `side_door`, `bottle_1`-`5`, `plate_1`-`3`, `notice`, `letter`, `leaflet`, `pill_bottle`, `sixpack`, `calendar_day1`-`3` |
| `rosie_room` 5 x 4.9 m | star wallpaper, bed with quilt, nightstand, fairy lights, closet, desk, toy box, mobile, plush toys | `dress_rooms.py` | `closet_door`, `suitcase`, `suitcase_lid`, `toy_truck`, `toy_wheel` |
| `bathroom` 2.1 x 4.9 m | tiles, tub with curtain, toilet, sink, mirror | `dress_rooms.py` | – |
| `garage` 6.7 x 9 m | tow truck, workbench, tool wall, Rosie's tools, shelves, radio, roll-up door, hanging lamp, tubes | `dress_garage.py`, `vehicles.py` | `garage_door`, `truck`, `truck_hood`, `tarp`, `tarp_pile`, `sign_floor`, `wrench` |
| `driveway` (outside) | house front and roof, lawn, path, curb, street, pastel houses, trees, fence, street lamp | `exterior.py`, `dress_garage.py` | `gloria_car`, `gloria_car_hood`, `jen_car`, `jen_car_hood`, `sign_wall` |

**Lights:** `hall_bulb`, `kitchen_pendant`, `fridge_glow`, `living_lamp`, `living_ceiling`, `rosie_nightlight`, `closet_light`, `bath_mirror`, `garage_lamp`, `garage_tubes`, `porch_light`, `street_lamp`, `sign_glow`, `truck_lights`, `gloria_car_lights`, `jen_car_lights`.

## Set `diner` (rig: diner, bright); added in ep. 1
- Gloria's Diner, 12 x 8 m at x = 200, built in `diner.py`: checker floor, booths, counter with stools, back bar, pie case, register, jukebox, clock, menu board, storefront and street.
- **Movable:** `diner_door`, `mug_ben`, `pancakes`, `diner_car_a`, `diner_car_b`. **Seats:** 3 booth marks, 3 stools for extras.
- **Lights:** `diner_panels`, `diner_panels_b`, `diner_panels_c`, `diner_pendants`, `diner_backbar`, `diner_kitchen`, `diner_street`.

## Parts for new sets
- **Furniture and small props** (`props.py`): couch, armchair, tables, chair, cabinet, bookshelf, books, floor lamp, bulb, ceiling bowl, curtain, rug, bottle, can, mug, plate, picture, plant, papers, radiator, shoes.
- **Vehicles** (`vehicles.py`): sedan and hatchback (`car`), `tow_truck`, all with engines under the hoods.
- **Architecture** (`plan.py` = floor plan, `arch.py`): walls, floors, ceilings, doors, windows, skirting, cornice, wainscot, tiles, roll-up door.
- **Materials** (`mats.py`): paint, wood, fabric, metal, car paint, plastic, glass, glow, sign.
- **Textures** (`textures.py` → `tex/`): 5 wallpapers (hall, kitchen, living, Rosie, diner), wood and tile floors, rugs, plaster, brick, siding, shingles, concrete, cinderblock, pegboard, vinyl, weave, 3 wall pictures.
- **Signs and papers** (`signs.py` → `signs/`): calendar days 1-3, bank notice, Child Services letter, clinic leaflet, HALE AUTO sign (front and back), diner sign and menu, cereal boxes, milk carton, number plates, Rosie's drawing, shop signs, jukebox.

## Cast (`models/dayone/cast/`; the user approved the designs)
- **Figures:** `ben`, `jen`, `rosie`, `ray`, `gloria`, `extra_a`, `extra_b`, `extra_c`.
- **Expressions:** neutral, tired, happy, smile, soft, sad, crying, shock, suspicious, angry, worried, scared, flinch, ashamed, pained, tearful, relieved, determined.
- **Poses:** stand, arms_crossed, head_hands, cry_arm, offer, point, phone, carry, hold, work, stir, wave, hands_hips, sit, lie, walk, run, hug, shield, peek, cower.
- **Story marks:** `shakyHands`, `sweat` (Ben), `bruiseWrist` (Jen, front view only). **`glow` 0 / 1 / 2** (Ben and Jen): burnt out, recovering, healthy. Ep. 1 uses 0.
- **`idle`** (film seconds) goes on every figure in every frame. **`awake: true`** keeps the eyes open in pose `lie`.
- **Weak spots:** `arms_crossed` hides one hand; seated side views are simple.
- **Phone screens, subtitles, end card:** `models/captions/`.

## Rules for using the sets
- Suitcase insert: `closet_door` at 95 and `closet_light` on.
- Truck engine: hide `tarp`, show `tarp_pile`, then open `truck_hood`.
- Lit sign: show `sign_wall`, turn on `sign_glow`, hide `sign_floor`.
- Bathroom mirror plane is z = −10.97: put the mirrored card behind it with `in_mirror`.
- Hidden at rest: `hole_patch`, `calendar_day2`, `calendar_day3`, `tarp_pile`, `sign_wall`.
- Keep each rig's default light levels unless the story switches a light.
- A locked-off look costs ~2 min of GPU whatever its length; each second of a moving door or fast camera costs ~30 min.
- The sets are built in their start-of-ep.-1 state. The story hides and shows props to reach the later state (progress.md, "State of the world").
