import {
  buildPublishBatchFrames,
  materializeFrames,
} from "./demo-claim-frames";
import { demoClaimRealPlayback } from "./demo-claim-real";

export const demoClaimRealFrames =
  buildPublishBatchFrames(demoClaimRealPlayback);

export const demoClaimRealMaterializedFrames = materializeFrames(
  demoClaimRealFrames,
);