// Every Remotion composition of the project is registered here: today only the 2D layer (subtitles, phone screens,
// end card, cast sheets; ids C-…) from models/captions/compositions.tsx. The picture itself is rendered by Blender.
// Importing a missing file breaks the bundle. Sizes come from models/frame.ts (1920x1080, 30 fps).
import React from "react";
import { CastCompositions } from "../../models/captions/compositions";

export const RemotionRoot: React.FC = () => <CastCompositions />;
