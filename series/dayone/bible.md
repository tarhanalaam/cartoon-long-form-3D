# Day One: series bible

The law for every episode (SKILL.md "Series files"). Where we are: `progress.md`. What is built: `inventory.md`. Read it before writing an episode; update the ledgers and the
episode log after delivering one. Reusable code lives in `models/dayone/` and `models/assets/dayone/`.

## Premise and engine
- **Premise:** Ben, a sober 31-year-old mechanic, wakes up in the body of Frank Hale, 46, a violent drunk. Frank's wife Jen and their daughter Rosie are afraid of him. Ben grew up with a father exactly like Frank and swore he'd never become him. Now he is him.
- **Engine:** dramatic irony (the family sees Frank; the viewer knows it's Ben). Two inner voices: Ben (what he means) and Jen (how she reads it). The thaw ladder: Rosie trusts first; Jen's slow thaw runs the series. Outside advantage: Ben's mechanic's hands (the tow truck, the garage, the neighbours' cars, the hole in the wall). Inherited cost: Frank's violence, debts, licence, buddy and reputation, and Frank's own body in withdrawal.
- **Spine:** recovery. Every episode is another day on the sober calendar. Ben gets the body sober the safe way (clinic, pills for the shakes, daily check-ins) and repairs what Frank broke, one thing at a time.
- **Working title, ep. 1:** "He Woke Up as the Drunk She Feared".

## Series rules
- **Violence is backstory, never shown.** Nobody is hit on screen, no blood, no flashback of a blow. Frank's violence plays through fear and consequences: Jen's flinch, the bruise under her sleeve, the hole in the hallway wall, Rosie hiding when a door slams, Jen stepping between him and Rosie. Frank never hurt Rosie; she's afraid of the shouting.
- **Safe messaging.** Ben never asks Jen to stay, forgive or trust him ("You don't owe me anything."). Her caution is always shown as smart and right. The story is fantasy (a different man in the body), never "abusers change if you wait".
- **Recovery facts are checked.** A heavy drinker who stops suddenly can have seizures at 24-48 h and delirium tremens at 48-72 h; supervised detox is the safe route (Cleveland Clinic, Hazelden Betty Ford). Ben knows this from his own father ("He tried to quit cold once. He ended up in the ER.").
- **Emotion first.** Every line carries its emotion as an audio tag; every face shows a clear, strong expression at the size it appears on screen; listeners always react.
- **Originality:** before writing an episode, also read `private/dayone/originality_rules.md` if present.

## Cast sheet

Card design follows SKILL.md "Characters (cards)". Ben, Jen and Rosie are a fair-skinned family; Ray and Gloria have their own tones. Designs approved by the user 2026-12-23.

Voices were picked from the ElevenLabs library descriptions (list calls only). The lead generates every take through the ElevenLabs connector (one take per call) after a casting test the user approves; the user reviews. Model: `eleven_v4` or `eleven_v3` (decided at the casting test). Settings: stability 0.5; no speed setting on these models, so the clips are sped up 1.1× in post with the pitch kept.

### BEN (in Frank Hale's body): hero
- **Body:** Frank Hale, 46. **Mind:** Ben, 31, a mechanic from another town, sober all his life because of his father. Ben's own face is never shown in ep. 1.
- **Signature:** **rust-orange** work shirt over a grey tee, work trousers, boots. Stubble, heavy brows, a tired worn face.
- **Card notes:** big man, small tired blue-grey eyes (big only in shock and fear), heavy brown brows, messy sandy-brown hair greying at the sides, stubble, ruddy nose and cheeks, drinker's belly, one old stain on the tee. Story marks: `shakyHands` (withdrawal tremor, fades over the series), `sweat` (withdrawal). `glow` 0 / 1 / 2 as he recovers.
- **Voice:** Miller, Relatable Dad Vibe, `pCL8Ua4MoAGISUaDmw69`. Backup: Gravelly Charm, `odTaIOPU0JBNTD3hBLmJ`.
- **Speech:** plain, practical, a mechanic's metaphors ("You don't fix an engine by yelling at it."); dry jokes under stress; says his plan out loud.
- **Knows:** nothing of Frank's life except what he finds; recognises every sign of a drinker's house from his childhood. **Believes** he has no right to be forgiven, only to fix things.

### JEN HALE: doubter, wife, 38
- **Signature:** **teal** scrubs, a grey cardigan with the sleeves pulled down, hair in a clip, a hospital lanyard, dark circles under the eyes.
- **Card notes:** light-brown hair twisted up in an amber clip with loose strands, big green eyes under tired lids, purple shadows under the eyes, pale. `glow` 0 / 1 / 2 as she rests. Story mark: `bruiseWrist` (a fading bruise, seen only when a sleeve slips; gone by ~ep. 3).
- **Job:** ER nurse, **12-hour shifts every day** (7 a.m. to 7 p.m.), extra shifts to cover Frank's debts. Home only at dawn and at night.
- **Voice:** Lena, Relatable Mom, `roYauZ4bOLAKvVZTPLre`. Backup: Willow, Warm Southern Alto, `SghYLzHiVHKikC7viQh2`. Must reach fear and crying (checked in the casting test).
- **Speech:** short, careful, never provokes him out loud; sharp, scared and exhausted in her thoughts. A nurse's precision ("Two days. It always lasts two days.").
- **Knows:** every one of Frank's patterns, apologies and promises. **Plans** to leave on the 30th with Rosie (suitcase hidden in Rosie's closet; her sister Dana is waiting). **Believes** kindness from Frank is a setup for the next blow-up.

### ROSIE HALE: innocent, daughter, 6
- **Signature:** **yellow** jacket over a blue-and-cream striped dress, honey-blonde low pigtails with coral ties, a yellow star hair clip, red sneakers. Carries a toy tow truck with a broken wheel (a 3D prop; fixed in ep. 1).
- **Card notes:** small and round, near-adult head size, huge green eyes (Jen's), rosy cheeks.
- **Voice:** Candy, Girly and Sweet, `Nggzl2QAXh3OijoXD116`. Backup: Voice Design (ask first).
- **Speech:** says what she sees; simple wants, mistaken logic ("Is Daddy's sickness gone?"); names her tools ("the purple wrench").
- **Knows:** to go quiet when Daddy shouts; that Mommy has a "secret suitcase". **Believes** Daddy is sick, not bad.

### RAY: recurring, Frank's drinking buddy, 50s
- **Signature:** **olive** jacket, a brown cap with a cream badge, grey hair and brows, a loose grin.
- **Voice:** Callum, Husky Trickster, `N2lVS1w4EtoT3dr4eOWO` (premade: uses no voice slot). Backup: Vane, Rugged and gravelly, `cymHWdiF8WjUCg6vvFxx`.
- **Speech:** friendly on top, pushy underneath; calls Frank "Frankie". Holds the $380 bar tab at Lucky's.

### GLORIA: recurring, diner owner, 60
- **Signature:** **cherry-red** apron over a white short-sleeved blouse, grey curls, brown skin, laugh lines.
- **Voice:** Lisa, Sassy & Southern, `0Dvipv2dq3aPxwjmdIBO`. Backup: Latrice, `tmHt9OXLAa0z2IPF4k0Y`.
- **Speech:** tart, blunt, protective of Jen; the outsider who praises once she's seen it. Runs Gloria's Diner.

### Off-screen
- **DANA:** Jen's sister, two hours away; texts only. Has a room ready for Jen and Rosie.
- **The clinic** (Millbrook Community Clinic, phone screen), **the bank** (garage loan), **Child Services** (letters).
- **Ben's father:** a memory only ("I'm the man my father was.").
- **Extras:** greyscale (diner regulars).

## Sets
| Set | Rooms | Rigs | Key practical per room |
|---|---|---|---|
| `home` (one connected set) | hallway (front door, the hole in the wall), kitchen (open plan with the living area: fridge + sober calendar, sink, back door), rosie_room (small bed, closet with the suitcase, a chair), bathroom (mirror), garage (tow truck, workbench, HALE AUTO sign, roll-up door), driveway (curb apron, sign mount, Jen's car, painted street) | night, morning, day, sunset | hallway: bare ceiling bulb; kitchen: pendant over the table + fridge glow; rosie_room: star nightlight; bathroom: mirror bulb; garage: hanging work lamp; driveway: street lamp / the lit sign |
| `diner` (bright, clean) | diner: counter, booths, menu board | diner | ceiling panels (luma ~0.6, low saturation) |

**Dressing state (log changes per episode):**
- **Start of ep. 1:** the hole in the hallway wall; bottles behind the cereal and by the couch; the red bank notice ($4,200 past due on the garage loan by the 30th) on the counter; dirty dishes; the suitcase hidden in Rosie's closet; the tow truck under a dusty tarp; the HALE AUTO sign face-down on the garage floor; Rosie's room is the one warm, cared-for room.
- **End of ep. 1 (delivered):** bottles gone; the hole patched; the sober calendar on DAY 3; the tow truck uncovered; the sign mounted and lit; Rosie's toy fixed; Jen's car running; the suitcase zipped and still in the closet.

## Relationship ledger (thaw stage after each episode)
| Pair | Start of ep. 1 | After ep. 1 |
|---|---|---|
| Ben → Rosie | she hides from Frank's shouting | trusts: helps in the garage, "the purple wrench" |
| Ben → Jen | terrified, planning to leave on the 30th | "…Thanks." The suitcase stays packed, but in the closet |
| Ben → Gloria | despises Frank, protective of Jen | impressed: "Who are you?"; posts about Hale's |
| Ben → Ray | drinking buddies | refused at the back door; not finished with Frank |

## Thread ledger
| Thread | Planted | Payoff |
|---|---|---|
| Jen leaves on the 30th (the suitcase) | ep. 1, sc. 3 | open |
| $4,200 past due on the garage loan by the 30th | ep. 1, sc. 2 | open (ep. 1 ends at $1,271.40 in the bank) |
| The sober-days calendar | ep. 1, sc. 5 | ongoing (Day 3 at the end of ep. 1) |
| Child Services home visit in 14 days | ep. 1, sc. 13 | open |
| Ray and the $380 tab at Lucky's | ep. 1, sc. 11 | open |
| The suspended licence (DUI) | ep. 1 | open |
| Where is the real Frank? / How did Ben get here? | ep. 1, sc. 1 | open |
| HALE AUTO reopens (Gloria's post, 12 bookings) | ep. 1, sc. 9 "Tell people Hale's is open." | partly paid ep. 1, sc. 16; open |
| "Daddy doesn't fix things, baby. Daddy breaks them." | ep. 1, sc. 3 | callback ep. 1, sc. 18: "He fixes things now." |

## Episode log
| Ep. | Title | Date | Length | Results |
|---|---|---|---|---|
| 1 (video_1) | He Woke Up as the Drunk She Feared | first picture 2026-12-22, rejected; Blender version delivered 2026-12-26 | 10:40.5 (19,216 f) | 189 shots, 17.7/min; 4 voices (ElevenLabs v4); mix −15 LUFS. Not uploaded yet |
