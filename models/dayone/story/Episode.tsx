// L-Ep1: the episode picture in three.js, one frame = frameState(f) (direct.ts) drawn with world's sets (world3) and
// the cards (cards.ts). No subtitles or phone overlays here: cast's overlay layer is composited on top at the end.
//
// inputProps: { quality?: "blockout" | "baked" | "auto" (default auto: baked where every room a scene shows is in its
// bake json), debug?: boolean (shot / scene / time label) }
//   stills: REMOTION_TMP=<abs>/video_1/tmp/remotion/lead node scripts/remotion_stills.mjs L-Ep1-Debug video_1/tmp/stills/ep_ 0,300 0.5
import React, { useEffect, useMemo, useRef, useState } from "react";
import * as THREE from "three";
import { AbsoluteFill, continueRender, delayRender, getInputProps, staticFile, useCurrentFrame } from "remotion";
import { ThreeCanvas } from "@remotion/three";
import { useThree } from "@react-three/fiber";
import { W, H, FPS, pxK } from "../../frame";
import { loadSet, Post, NOINK, lightCard, RIG3, DYNS, setCalendarDay, setSignGlow, type Rig, type SetName, type Quality } from "../world3";
import { W2CD } from "../world3/blockout";
import "./ep1/scenes";
import { frameState, SHOTS, markP, type FrameState, type FigState } from "./direct";
import { drawCard, cardKey, handAt, DESIGN, type CardState } from "./cards";
import { roomAt, type V3 } from "./marks";

const D = Math.PI / 180;
const inProps = () => {
  const p = getInputProps() as { quality?: Quality | "auto"; debug?: boolean };
  return { quality: (p.quality ?? "auto") as Quality | "auto", debug: !!p.debug };
};

// ---------------- sets ----------------
/** the rooms each scene shows (cameras + people, at each shot's start and end) */
let SCENE_ROOMS: Map<number, Set<string>> | null = null;
const sceneRooms = () => {
  if (SCENE_ROOMS) return SCENE_ROOMS;
  const m = new Map<number, Set<string>>();
  for (const sh of SHOTS) {
    const r = m.get(sh.scene) ?? new Set<string>(); m.set(sh.scene, r);
    for (const f of [sh.a, Math.max(sh.a, sh.b - 1)]) {
      const st = frameState(f);
      for (const p of [st.cam.pos, ...st.figs.filter((g) => !g.hide).map((g) => g.p)]) { const k = roomAt(sh.set, p); if (k) r.add(k); }
    }
  }
  return (SCENE_ROOMS = m);
};
/** rooms baked per "set_rig" (world writes "rooms" into each bake's json); filled by loadBakes() */
const BAKED_ROOMS = new Map<string, Set<string>>();
const loadBakes = async () => {
  await Promise.all([...new Set(SHOTS.map((s) => `${s.set}_${s.rig}`))].map(async (k) => {
    try {
      const r = await fetch(staticFile(`dayone/baked/${k}.json`));
      if (r.ok) { const j = await r.json(); if (Array.isArray(j.rooms)) BAKED_ROOMS.set(k, new Set(j.rooms)); }
    } catch { /* not baked yet */ }
  }));
};
/** a scene is drawn baked only when every room it shows is in its rig's bake */
const sceneBaked = (s: { scene: number; set: string; rig: string }) => {
  const b = BAKED_ROOMS.get(`${s.set}_${s.rig}`), r = sceneRooms().get(s.scene);
  return !!b && !!r && r.size > 0 && [...r].every((k) => b.has(k));
};
const keyOf = (s: { scene: number; set: string; rig: string }, quality: Quality | "auto") =>
  `${s.set}|${s.rig}|${quality === "auto" ? (sceneBaked(s) ? "baked" : "blockout") : quality}`;
const setKeys = (quality: Quality | "auto") => [...new Set(SHOTS.map((s) => keyOf(s, quality)))];
const setCache = new Map<string, THREE.Group>();
let setsPromise: Promise<void> | null = null;
const loadAll = (quality: Quality | "auto") =>
  (setsPromise ??= loadBakes().then(() => Promise.all(setKeys(quality).map(async (k) => {
    const [set, rig, q] = k.split("|") as [SetName, Rig, Quality];
    const g = await loadSet(set, rig, { quality: q });
    g.traverse((o) => {
      if (o.name.startsWith("dyn_")) {
        o.userData.rest = { p: o.position.clone(), q: o.quaternion.clone() };
        // the prop's centre relative to its pivot (to put a held prop's centre in the hand)
        const b = new THREE.Box3().setFromObject(o), c = b.getCenter(new THREE.Vector3());
        o.updateWorldMatrix(true, false);
        o.userData.centre = c.sub(new THREE.Vector3().setFromMatrixPosition(o.matrixWorld));
      }
    });
    setCache.set(k, g);
  }))).then(() => undefined));

/** put an object's origin at a world position, whatever its parent (baked dyn_* sit under WORLD_ROOT, +90 deg about X:
 *  never write world values into the local transform, SKILL.md "Episode renderer") */
const moveTo = (o: THREE.Object3D, w: THREE.Vector3) => {
  o.parent?.updateWorldMatrix(true, false);
  o.position.copy(o.parent ? o.parent.worldToLocal(w.clone()) : w);
};
/** open a moving part by k (0..1) of its open value in world's DYNS table: a rotation about the WORLD axis through
 *  its origin (the hinge), or a slide along the world axis; the rest transform was restored first */
const openDyn = (o: THREE.Object3D, name: string, k: number) => {
  const d = DYNS[name];
  if (!d || d.open === null || d.motion === "prop") return;
  const rest = o.userData.rest as { p: THREE.Vector3; q: THREE.Quaternion };
  o.parent!.updateMatrixWorld(true);
  const axis = new THREE.Vector3(...(d.axis as [number, number, number]));
  if (d.motion === "slide") {
    const w = rest.p.clone().applyMatrix4(o.parent!.matrixWorld).addScaledVector(axis, d.open * k);
    moveTo(o, w);
  } else {
    const pq = o.parent!.getWorldQuaternion(new THREE.Quaternion());
    const local = axis.applyQuaternion(pq.invert()).normalize();
    o.quaternion.copy(rest.q).premultiply(new THREE.Quaternion().setFromAxisAngle(local, d.open * k * D));
  }
};

// ---------------- cards ----------------
const LADDER = [256, 400, 640, 900, 1300, 1800, 2400];
const texCache = new Map<string, THREE.CanvasTexture>();
const cardTex = (s: CardState, screenPx: number) => {
  const ch = LADDER.find((v) => v >= 1.2 * screenPx * (DESIGN.h / 950)) ?? LADDER[LADDER.length - 1];
  const key = cardKey(s) + "@" + ch;
  let t = texCache.get(key);
  if (t) { texCache.delete(key); texCache.set(key, t); return t; } // LRU touch
  const cv = document.createElement("canvas");
  cv.width = Math.round((ch * DESIGN.w) / DESIGN.h); cv.height = ch;
  const ctx = cv.getContext("2d")!;
  ctx.scale(ch / DESIGN.h, ch / DESIGN.h);
  drawCard(ctx, s);
  t = new THREE.CanvasTexture(cv);
  t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4;
  texCache.set(key, t);
  while (texCache.size > 160) { const [k0, t0] = texCache.entries().next().value!; t0.dispose(); texCache.delete(k0); }
  return t;
};

const shadowTex = (() => {
  let t: THREE.CanvasTexture | null = null;
  return () => {
    if (t) return t;
    const cv = document.createElement("canvas"); cv.width = cv.height = 128;
    const c = cv.getContext("2d")!, g = c.createRadialGradient(64, 64, 4, 64, 64, 62);
    g.addColorStop(0, "rgba(0,0,0,0.55)"); g.addColorStop(1, "rgba(0,0,0,0)");
    c.fillStyle = g; c.fillRect(0, 0, 128, 128);
    return (t = new THREE.CanvasTexture(cv));
  };
})();

type CardMesh = { card: THREE.Mesh; shadow: THREE.Mesh; mat: THREE.MeshBasicMaterial; lit: Map<string, THREE.MeshLambertMaterial> };
const makeCardMesh = (): CardMesh => {
  const geo = new THREE.PlaneGeometry(1, 1);
  geo.translate(0, 0.5 - (DESIGN.h - DESIGN.sole[1]) / DESIGN.h, 0); // soles at the origin
  const mat = new THREE.MeshBasicMaterial({ transparent: true, alphaTest: 0.35, side: THREE.DoubleSide, toneMapped: true });
  const card = new THREE.Mesh(geo, mat); card.layers.set(NOINK); card.renderOrder = 2;
  const smat = new THREE.MeshBasicMaterial({ map: shadowTex(), transparent: true, depthWrite: false });
  const shadow = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), smat); shadow.rotation.x = -Math.PI / 2; shadow.layers.set(NOINK);
  return { card, shadow, mat, lit: new Map() };
};

/** world position of a figure's hand (for held props): billboard right = camera right on the ground plane */
const handWorld = (fg: FigState, side: "L" | "R", camPos: V3): THREE.Vector3 => {
  const st = toCard(fg);
  const [hx, hy] = handAt(st, side);
  const k = fg.h / 950;
  const yaw = Math.atan2(camPos[0] - fg.p[0], camPos[2] - fg.p[2]);
  const right = new THREE.Vector3(Math.cos(yaw), 0, -Math.sin(yaw));
  const toward = new THREE.Vector3(Math.sin(yaw), 0, Math.cos(yaw));
  return new THREE.Vector3(...fg.p).addScaledVector(right, (hx - DESIGN.sole[0]) * k)
    .add(new THREE.Vector3(0, (DESIGN.sole[1] - hy) * k, 0)).addScaledVector(toward, 0.06);
};

/** canvas angle (rad, y down) of the rig's key light as seen from the camera, quantized to 15 deg for card reuse */
let LIGHT = 0;
const lightAngle = (rig: Rig, cam: THREE.Camera) => {
  const k = new THREE.Vector3(...RIG3[rig].key).normalize();
  const right = new THREE.Vector3().setFromMatrixColumn(cam.matrixWorld, 0), up = new THREE.Vector3().setFromMatrixColumn(cam.matrixWorld, 1);
  const a = Math.atan2(-k.dot(up), k.dot(right));
  return Math.round(a / (Math.PI / 12)) * (Math.PI / 12);
};
const toCard = (fg: FigState, over: Partial<CardState> = {}): CardState => ({
  who: fg.who, expr: fg.expr, pose: fg.pose, view: fg.view, mirror: fg.mirror, mouth: fg.mouth, blink: fg.blink, look: fg.look,
  headTilt: fg.headTilt, arm: fg.arm, phase: fg.phase, light: LIGHT, marks: fg.marks, seated: fg.seated, ...over,
});

// ---------------- the frame ----------------
const Stage: React.FC<{ st: FrameState; group: THREE.Group; onDrawn: () => void }> = ({ st, group, onDrawn }) => {
  const { camera, scene, advance } = useThree();
  // a ThreeCanvas whose content arrives after mount never redraws by itself: draw, then release
  useEffect(() => { advance(performance.now()); onDrawn(); }, [st.f, advance, onDrawn]);
  const cards = useRef(new Map<string, CardMesh>());
  const cardRoot = useMemo(() => { const g = new THREE.Group(); g.name = "cards"; return g; }, []);
  const c = camera as THREE.PerspectiveCamera;
  const cam = st.cam;

  // camera
  c.position.set(...cam.pos); c.fov = cam.fov; c.near = 0.03; c.far = 500;
  c.up.set(0, 1, 0); c.lookAt(...cam.look);
  if (cam.roll) c.rotateZ(cam.roll * D);
  c.updateProjectionMatrix(); c.updateMatrixWorld();
  scene.background = new THREE.Color(group.userData.background ?? "#101020");
  LIGHT = lightAngle(st.rig, c);

  // props + doors
  const figBy = new Map(st.figs.map((f) => [f.who, f]));
  group.traverse((o) => {
    const name = o.userData.bl as string | undefined;
    if (!name || !o.userData.rest) return;
    o.position.copy(o.userData.rest.p); o.quaternion.copy(o.userData.rest.q); o.visible = true;
    const ps = st.props[name];
    if (!ps) return;
    if (ps.hide) { o.visible = false; return; }
    if (ps.hand && figBy.get(ps.hand[0]) && !figBy.get(ps.hand[0])!.hide) {
      const hw = handWorld(figBy.get(ps.hand[0])!, ps.hand[1], cam.pos);
      moveTo(o, hw.sub(o.userData.centre as THREE.Vector3));
    } else if (ps.p) moveTo(o, new THREE.Vector3(...ps.p));
    if (ps.open) openDyn(o, name, ps.open);
  });
  setCalendarDay(group, st.fx.calendar);
  setSignGlow(group, st.fx.sign);

  // practical lights: intensity = power x W2CD x on (the scene's override, else the rig's default)
  group.traverse((o) => {
    const L = o as THREE.PointLight;
    if (!L.isPointLight || !o.userData.bl) return;
    const on = st.lights[o.userData.bl] ?? o.userData.on ?? 0;
    L.intensity = (o.userData.power ?? 0) * W2CD * on;
  });

  // cards (+ a mirrored copy behind the glass in mirror shots)
  const list: { key: string; fg: FigState; p: V3; state: CardState; dim: number; scale?: number }[] = [];
  for (const fg of st.figs) if (!fg.hide) list.push({ key: fg.who, fg, p: fg.p, state: toCard(fg), dim: 1 });
  const spec = st.shot.spec;
  if (spec.t === "M") {
    const fg = figBy.get(spec.who);
    if (fg) {
      const g = typeof spec.glass === "string" ? markP(st.set, spec.glass) : spec.glass;
      const dx = g[0] - fg.p[0], dz = g[2] - fg.p[2], dl = Math.hypot(dx, dz) || 1, n = [dx / dl, dz / dl];
      const R: V3 = [g[0] + dx, fg.p[1], g[2] + dz]; // the true reflection (the figure mirrored through the glass)
      // slide it along the lens ray onto the glass plane, scaled to look the same: it can't hide behind a wall
      const C = cam.pos, num = (g[0] - C[0]) * n[0] + (g[2] - C[2]) * n[1], den = (R[0] - C[0]) * n[0] + (R[2] - C[2]) * n[1];
      const k = den > 1e-3 ? Math.min(1, (num + 0.015) / den) : 1;
      const P: V3 = [C[0] + (R[0] - C[0]) * k, C[1] + (R[1] - C[1]) * k, C[2] + (R[2] - C[2]) * k];
      list.push({ key: fg.who + "_refl", fg, p: P, state: toCard(fg, { view: "front", mirror: !fg.mirror }), dim: 0.62, scale: k });
    }
  }
  const used = new Set<string>();
  const camV = new THREE.Vector3(...cam.pos);
  const tanH = Math.tan((cam.fov * D) / 2);
  for (const it of list) {
    let cm = cards.current.get(it.key);
    if (!cm) { cm = makeCardMesh(); cards.current.set(it.key, cm); cardRoot.add(cm.card, cm.shadow); }
    used.add(it.key);
    const k = (it.fg.h / 950) * (it.scale ?? 1);
    const pos = new THREE.Vector3(...it.p);
    const dist = Math.max(0.2, pos.distanceTo(camV));
    const screenPx = ((it.fg.h * (it.scale ?? 1)) / (2 * dist * tanH)) * H;
    // one lit card material per (rig, dim) from world's lightCard; per frame only the texture changes
    const tex = cardTex(it.state, screenPx), lk = `${st.rig}|${it.dim}`;
    let lm = cm.lit.get(lk);
    if (!lm) {
      cm.mat.map = tex;
      lm = lightCard(cm.mat, st.rig, cm.card) as THREE.MeshLambertMaterial;
      if (it.dim !== 1) { lm.color.multiplyScalar(it.dim); lm.emissive.multiplyScalar(it.dim); }
      cm.lit.set(lk, lm);
    }
    cm.card.material = lm;
    lm.map = tex; lm.emissiveMap = tex;
    (cm.card.customDistanceMaterial as THREE.MeshDistanceMaterial).map = tex;
    (cm.card.customDepthMaterial as THREE.MeshDepthMaterial).map = tex;
    cm.card.castShadow = !it.key.endsWith("_refl");
    cm.card.scale.set(DESIGN.w * k, DESIGN.h * k, 1);
    cm.card.position.copy(pos);
    const yaw = Math.atan2(cam.pos[0] - it.p[0], cam.pos[2] - it.p[2]);
    cm.card.rotation.set(0, yaw, it.state.pose === "lie" ? Math.PI / 2 : 0);
    cm.card.visible = true;
    const sitting = it.state.pose === "sit" || it.state.pose === "lie" || !!it.state.seated;
    cm.shadow.visible = !it.key.endsWith("_refl") && !sitting;
    cm.shadow.position.set(it.p[0], it.p[1] + 0.004, it.p[2]);
    cm.shadow.scale.set(it.fg.h * 0.42, it.fg.h * 0.24, 1);
  }
  for (const [k, cm] of cards.current) if (!used.has(k)) { cm.card.visible = false; cm.shadow.visible = false; }

  return (
    <>
      <primitive object={group} dispose={null} />
      <primitive object={cardRoot} dispose={null} />
      <Post cInf={cam.cInf} focus={cam.focus} dim={st.dim} blur={st.blur} rig={st.rig} />
    </>
  );
};

export const Episode: React.FC<{ debug?: boolean }> = (props) => {
  const f = useCurrentFrame();
  const { quality } = inProps();
  const debug = props.debug || inProps().debug;
  const [ready, setReady] = useState(setsPromise !== null && setCache.size > 0 && setCache.size === setKeys(quality).length);
  const [handle] = useState(() => (ready ? null : delayRender("episode sets")));
  useEffect(() => {
    if (ready) return;
    loadAll(quality).then(() => { setReady(true); if (handle !== null) continueRender(handle); });
  }, [ready, quality, handle]);
  const st = useMemo(() => frameState(f), [f]);
  // hold every frame until the canvas has really drawn it
  const [frameH, setFrameH] = useState<number | null>(null);
  useEffect(() => { const h = delayRender("episode frame " + f); setFrameH(h); return () => continueRender(h); }, [f]);
  const onDrawn = React.useCallback(() => { if (frameH !== null) continueRender(frameH); }, [frameH]);
  const group = ready ? setCache.get(keyOf(st, quality)) ?? null : null;
  const black = Math.max(st.fade, 0);
  const lift = st.shot.spec.t === "C" ? st.shot.spec.lift ?? 1 : 1;
  const k = pxK(H);
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      <AbsoluteFill style={lift !== 1 ? { filter: `brightness(${lift})` } : undefined}>
        <ThreeCanvas width={W} height={H} shadows gl={{ antialias: false, stencil: false, powerPreference: "high-performance" }}>
          {group && <Stage st={st} group={group} onDrawn={onDrawn} />}
        </ThreeCanvas>
      </AbsoluteFill>
      {black > 0 && <AbsoluteFill style={{ background: "#000", opacity: black }} />}
      {st.endDim > 0 && <AbsoluteFill style={{ background: "#000", opacity: st.endDim }} />}
      {debug && (
        <div style={{ position: "absolute", left: 18 * k, top: 14 * k, color: "#fff", font: `600 ${22 * k}px sans-serif`, textShadow: "0 0 6px #000" }}>
          f{f} {(f / FPS).toFixed(2)}s | sc{st.scene} shot{st.shot.id} {st.shot.spec.t}
          {"who" in st.shot.spec ? ` ${String(st.shot.spec.who)}` : ""}{"size" in st.shot.spec ? ` ${String(st.shot.spec.size)}` : ""}
          {"cam" in st.shot.spec ? ` ${String(st.shot.spec.cam)}` : ""} | {st.set}/{st.rig}
        </div>
      )}
    </AbsoluteFill>
  );
};
