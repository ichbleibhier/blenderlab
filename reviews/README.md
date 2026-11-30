# reviews/
One JSON file per video, written by the phone review site (https://ichbleibhier.github.io/blenderlab/).
Schema 2: `{id, decision: approve|reject, overall: 1-10|null, dims: {photoreal, satisfying, motion, hook, payoff, originality, lighting, sound, loop} (only the ones the user moved), liked: [tags], disliked: [tags], note: "exact words", at, via}`.
The poster posts only `approve`d videos. The cloud design runs read every file here and adapt.
