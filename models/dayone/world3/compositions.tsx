// Remotion registry of the WORLD session (HELPER A), "Day One". Owned by world: render-test and set compositions.
// Imported by scripts/remotion/Root.tsx (and by world3/entry.ts, world's own entry). Sizes: models/frame.ts.
//
// W-<set>-<rig>-<blk|baked>: one frame per camera mark of the set (marks.json kind "cam", in file order; the frame's
//   label names the mark), loaded with loadSet(). e.g. W-home-night-blk, W-home-night-baked, W-diner-diner-baked.
// W-Dyn-<rig>: the moving-object check on the BAKED set (falls back to the blockout): every door open, hoods up, the
//   garage door raised, the patch shown, the sign mounted + lit, calendar DAY 2, props moved through their parent
//   (SKILL.md "Episode renderer"). Frames = DYN_CAMS below.
//   ENTRY=models/dayone/world3/entry.ts REMOTION_TMP=<abs>/video_1/tmp/remotion/world \
//     node scripts/remotion_stills.mjs W-home-night-blk video_1/tmp/world/blk_ 0,1,2 0.5
import React, { useEffect, useMemo, useState } from "react";
import * as THREE from "three";
import { AbsoluteFill, Composition, continueRender, delayRender, useCurrentFrame } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { useThree } from "@react-three/fiber";
import { W, H, FPS } from "../../frame";
import marks from "../marks.json";
import { loadSet, Post, Rig, SetName, Quality, setSignGlow, setCalendarDay, DYNS } from "./index";
import { useDrawn, useFrameHold } from "./drawn";

type Mark = { p: number[]; yaw: number; kind: string; look?: number[]; fov?: number };
type SetMarks = { rooms: Record<string, number[]>; marks: Record<string, Mark> };
const MARKS = marks as unknown as Record<string, SetMarks>;
export const camMarks = (set: string) => Object.entries(MARKS[set].marks).filter(([, m]) => m.kind === "cam");

const Scene: React.FC<{ group: THREE.Group; cam: Mark; rig: Rig; f: number; onReady: () => void }> = ({ group, cam, rig, f, onReady }) => {
  const { camera, scene, gl } = useThree();
  useDrawn(f, onReady);
  gl.shadowMap.enabled = true;
  const c = camera as THREE.PerspectiveCamera;
  c.position.set(cam.p[0], cam.p[1], cam.p[2]);
  c.fov = cam.fov ?? 50; c.near = 0.05; c.far = 400;
  c.lookAt(cam.look![0], cam.look![1], cam.look![2]);
  c.updateProjectionMatrix(); c.updateMatrixWorld();
  scene.background = new THREE.Color(group.userData.background ?? "#101020");
  const focus = Math.hypot(cam.look![0] - cam.p[0], cam.look![1] - cam.p[1], cam.look![2] - cam.p[2]);
  return (
    <>
      <primitive object={group} dispose={null} />
      <Post cInf={0} focus={focus} rig={rig} ink={group.userData.quality !== "baked"} />
    </>
  );
};

/** load a set once per composition (Remotion holds the first frame until it arrives) */
function useSet(set: SetName, rig: Rig, quality: Quality, prep?: (g: THREE.Group) => void) {
  const [group, setGroup] = useState<THREE.Group | null>(null);
  const [handle] = useState(() => delayRender("loadSet " + set + " " + rig));
  useEffect(() => {
    loadSet(set, rig, { quality }).then((g) => { prep?.(g); setGroup(g); continueRender(handle); });
  }, [set, rig, quality, handle]);
  return group;
}

const Label: React.FC<{ text: string }> = ({ text }) => (
  <div style={{ position: "absolute", left: 24, top: 18, color: "#fff", font: "600 26px sans-serif", textShadow: "0 0 6px #000" }}>{text}</div>
);

/** props the story hides at the start of ep. 1 (world_to_lead.md): the set stills show that rest state */
const REST_HIDDEN = ["hole_patch", "spackle", "plate_1", "plate_2", "plate_3", "letter", "leaflet", "pill_bottle", "sixpack",
  "calendar_day1", "calendar_day2", "calendar_day3", "sign_wall", "gloria_car", "gloria_car_hood"];
function restState(g: THREE.Group) {
  for (const n of REST_HIDDEN) { const o = g.getObjectByName("dyn_" + n); if (o) o.visible = false; }
}

const SetCams: React.FC<{ set: SetName; rig: Rig; quality: Quality }> = ({ set, rig, quality }) => {
  const f = useCurrentFrame();
  const group = useSet(set, rig, quality, restState);
  const onReady = useFrameHold(f);
  const cams = camMarks(set);
  const [name, cam] = cams[Math.min(f, cams.length - 1)];
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <ThreeCanvas width={W} height={H} shadows gl={{ antialias: false, stencil: false, powerPreference: "high-performance" }}>
        {group && <Scene group={group} cam={cam} rig={rig} f={f} onReady={onReady} />}
      </ThreeCanvas>
      <Label text={`${f} ${name}  (${set} / ${rig} / ${group?.userData.quality ?? quality})`} />
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------- the moving-object check
/** world position -> the node's parent space (the baked GLB keeps dyn_ under WORLD_ROOT: SKILL.md "Episode renderer") */
function placeWorld(o: THREE.Object3D, w: THREE.Vector3) {
  o.parent!.updateMatrixWorld(true);
  o.position.copy(o.parent!.worldToLocal(w.clone()));
}
/** rotate a dyn about its WORLD axis by deg (from rest), converting the axis into the parent's frame */
function openDyn(group: THREE.Group, name: string, value: number) {
  const o = group.getObjectByName("dyn_" + name);
  const d = DYNS[name];
  if (!o || !d) return;
  if (o.userData.rest === undefined) o.userData.rest = { p: o.position.clone(), q: o.quaternion.clone() };
  const rest = o.userData.rest as { p: THREE.Vector3; q: THREE.Quaternion };
  o.parent!.updateMatrixWorld(true);
  const pq = new THREE.Quaternion(); o.parent!.getWorldQuaternion(pq);
  if (d.motion === "slide") {
    const wpos = new THREE.Vector3().copy(rest.p).applyMatrix4(o.parent!.matrixWorld)
      .add(new THREE.Vector3(...(d.axis as [number, number, number])).multiplyScalar(value));
    placeWorld(o, wpos);
  } else {
    const axisLocal = new THREE.Vector3(...(d.axis as [number, number, number])).applyQuaternion(pq.clone().invert()).normalize();
    o.quaternion.copy(rest.q).premultiply(new THREE.Quaternion().setFromAxisAngle(axisLocal, THREE.MathUtils.degToRad(value)));
  }
}
function prepDyn(g: THREE.Group) {
  for (const [n, d] of Object.entries(DYNS)) if (d.motion !== "prop" && d.open !== null) openDyn(g, n, d.open);
  const hide = ["tarp", "sign_floor", "toy_wheel", "calendar_day1", "calendar_day3"];
  for (const n of hide) { const o = g.getObjectByName("dyn_" + n); if (o) o.visible = false; }
  setCalendarDay(g, 2);
  setSignGlow(g, true);
  // a prop moved through its parent (world position): the wallet onto the floor outside Rosie's door
  const wallet = g.getObjectByName("dyn_wallet");
  if (wallet) placeWorld(wallet, new THREE.Vector3(1.62, 0.0, -6.45));
}
const DYN_CAMS: [string, Mark][] = [
  ["hallway doors + patch", { p: [0.9, 1.6, -8.6], kind: "cam", yaw: 0, look: [0.9, 1.0, -2.0], fov: 60 }],
  ["patch insert", { ...MARKS.home.marks["hallway.cam_hole"] }],
  ["front door", { p: [0.9, 1.5, -3.2], kind: "cam", yaw: 0, look: [0.8, 1.0, 0.6], fov: 55 }],
  ["back door, side door, calendar DAY 2", { p: [-1.0, 1.6, -0.9], kind: "cam", yaw: 0, look: [-3.6, 1.1, -4.6], fov: 62 }],
  ["garage: hood up, door raised", { ...MARKS.home.marks["garage.cam"] }],
  ["engine insert", { ...MARKS.home.marks["garage.cam_engine"] }],
  ["closet open, suitcase lid open", { ...MARKS.home.marks["rosie_room.cam_suitcase"] }],
  ["wallet at Rosie's door", { ...MARKS.home.marks["hallway.cam_keys"] }],
  ["sign lit, hoods up", { ...MARKS.home.marks["driveway.cam"] }],
  ["sign insert", { ...MARKS.home.marks["driveway.cam_sign_lit"] }],
];
const DynCheck: React.FC<{ rig: Rig }> = ({ rig }) => {
  const f = useCurrentFrame();
  const group = useSet("home", rig, "baked", prepDyn);
  const onReady = useFrameHold(f);
  const [name, cam] = DYN_CAMS[Math.min(f, DYN_CAMS.length - 1)];
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <ThreeCanvas width={W} height={H} shadows gl={{ antialias: false, stencil: false, powerPreference: "high-performance" }}>
        {group && <Scene group={group} cam={cam} rig={rig} f={f} onReady={onReady} />}
      </ThreeCanvas>
      <Label text={`${f} DYN: ${name}  (home / ${rig} / ${group?.userData.quality ?? "?"})`} />
    </AbsoluteFill>
  );
};

const HOME_RIGS: Rig[] = ["night", "morning", "day", "sunset"];
const VARIANTS: { set: SetName; rig: Rig }[] = [...HOME_RIGS.map((rig) => ({ set: "home" as SetName, rig })), { set: "diner", rig: "diner" }];

export const WorldCompositions: React.FC = () => {
  const list = useMemo(() => VARIANTS.flatMap(({ set, rig }) => (["blockout", "baked"] as Quality[]).map((quality) => ({ set, rig, quality }))), []);
  return (
    <>
      {list.map(({ set, rig, quality }) => (
        <Composition key={`${set}-${rig}-${quality}`} id={`W-${set}-${rig}-${quality === "blockout" ? "blk" : "baked"}`}
          component={() => <SetCams set={set} rig={rig} quality={quality} />}
          durationInFrames={camMarks(set).length} fps={FPS} width={W} height={H} />
      ))}
      {HOME_RIGS.map((rig) => (
        <Composition key={"dyn-" + rig} id={`W-Dyn-${rig}`} component={() => <DynCheck rig={rig} />}
          durationInFrames={DYN_CAMS.length} fps={FPS} width={W} height={H} />
      ))}
    </>
  );
};
