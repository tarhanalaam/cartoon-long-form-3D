// The phone over the middle of the shot (the picture behind is dimmed and blurred by the story's <Post>, not here).
// It fades in and out with that dim (0.2 s each side). Phone moments closer than 0.4 s keep the phone up and only
// change the screen.
import React, { useMemo } from "react";
import { AbsoluteFill, useCurrentFrame, useVideoConfig } from "remotion";
import { pxK } from "../frame";
import { FONT } from "./font";
import { clamp01, easeOut, Overlay, PhoneOverlay } from "./overlays";
import { PhoneScreen, SH, StatusBar, statusColor, SW } from "./screens";

const PAD = 12, TOP = 36, BRIDGE = 0.4;

type Slot = PhoneOverlay & { from: number; to: number; inK: boolean; outK: boolean };

const slots = (overlays: Overlay[]): Slot[] => {
  const p = overlays.filter((o): o is PhoneOverlay => o.kind === "phone").sort((a, b) => a.start - b.start);
  return p.map((o, i) => {
    const joinsPrev = i > 0 && o.start - p[i - 1].end < BRIDGE;
    const joinsNext = i + 1 < p.length && p[i + 1].start - o.end < BRIDGE;
    return { ...o, from: joinsPrev ? o.start : o.start - 0.12, to: joinsNext ? p[i + 1].start : o.end + 0.12, inK: !joinsPrev, outK: !joinsNext };
  });
};

export const Phone: React.FC<{ overlays: Overlay[] }> = ({ overlays }) => {
  const list = useMemo(() => slots(overlays), [overlays]);
  const f = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const t = f / fps;
  const o = list.find((x) => t >= x.from && t < x.to);
  if (!o) return null;
  const k = pxK(height);
  const i = o.inK ? easeOut(clamp01((t - o.from) / 0.22)) : 1;
  const x = o.outK ? clamp01((o.to - t) / 0.18) : 1;
  const a = Math.min(i, x);
  const w = SW + PAD * 2;
  return (
    <AbsoluteFill>
      <div style={{
        position: "absolute", left: (width / k - w) / 2 * k, top: TOP * k, width: w, height: SH + PAD * 2, transformOrigin: "0 0",
        transform: `scale(${k})`, opacity: a,
      }}>
        <div style={{
          position: "relative", transform: `translateY(${(1 - i) * 46}px) scale(${0.96 + 0.04 * a})`, padding: PAD, borderRadius: 66, background: "#0c0a12",
          boxShadow: "0 0 0 3px #544c66, 0 30px 80px rgba(0,0,0,0.6)",
        }}>
          <div style={{ position: "relative", width: SW, height: SH, borderRadius: 54, overflow: "hidden", fontFamily: FONT, textAlign: "left" }}>
            <PhoneScreen screen={o.screen} t={t - o.start} dur={o.end - o.start} />
            <StatusBar color={statusColor(o.screen)} />
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};
