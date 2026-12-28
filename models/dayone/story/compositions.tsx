// Remotion registry of the LEAD session: the episode picture. Imported by scripts/remotion/Root.tsx. Sizes: models/frame.ts.
//   L-Ep1       : the whole episode picture (Episode.tsx), no subtitles / overlays (cast's C-Overlay goes on top)
//   L-Ep1-Debug : the same with a shot / scene / time label (review stills)
import React from "react";
import { Composition } from "remotion";
import { W, H, FPS } from "../../frame";
import { Episode } from "./Episode";
import { TOTAL } from "./timeline";

export const StoryCompositions: React.FC = () => (
  <>
    <Composition id="L-Ep1" component={Episode} durationInFrames={TOTAL} fps={FPS} width={W} height={H} />
    <Composition id="L-Ep1-Debug" component={Episode} defaultProps={{ debug: true }} durationInFrames={TOTAL} fps={FPS} width={W} height={H} />
  </>
);
