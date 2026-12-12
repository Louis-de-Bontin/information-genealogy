/**
 * Compile-time guard: TypeScript contract and Convex validators must stay aligned.
 */
import type { InvestigationPlayback } from "./playback-contract";
import type { InvestigationPlaybackFromValidator } from "./playback-validators";

type AssertSame<A, B> = (<T>() => T extends A ? 1 : 2) extends <T>() => T extends B ? 1 : 2 ? true : never;

type _PlaybackMatchesValidator = AssertSame<InvestigationPlayback, InvestigationPlaybackFromValidator>;

declare const _playbackContractCheck: _PlaybackMatchesValidator;
void _playbackContractCheck;