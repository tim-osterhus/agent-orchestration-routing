# Code-first 3D and motion

Use plain JavaScript for flat motion graphics. Use Three.js when the scene needs 3D geometry, lighting, camera movement, or spatial interaction. A flat prototype can settle the beats before a 3D build.

Blender is not required for code-first authoring. Choose Browser when the deliverable must run in a target browser. Choose Complex when acceptance depends on an editable production scene, final offline render, or engine build. A Three.js scene can run live in a browser or serve as the source for an offline render.

- For repeatable captures, drive the scene at known times. Record the candidate, viewport, camera, and inputs. Fix the random seed when randomness affects the comparison.

- Use browser automation such as Playwright to capture key beats and replay interactions when available. Also inspect playback on the target. Frame captures do not prove pacing or runtime performance.

- For video delivery, use an encoder such as FFmpeg if assembling rendered frames. Play back the exported file to check timing and transitions.
