import {
  buildDemoClaimRevealFrames,
  materializeFrames,
} from "./demo-claim-frames";
import { demoClaimRealPlayback } from "./demo-claim-real";

export const demoClaimRealFrames =
  buildDemoClaimRevealFrames(demoClaimRealPlayback);

export const demoClaimRealMaterializedFrames = materializeFrames(
  demoClaimRealFrames,
);