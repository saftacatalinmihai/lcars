# Deck remodel: current practice, our pipeline, and the next slices (2026-10-22, main 0.298.6)

Number One's order of 2026-10-22 (thread main), for the captain: the next
stage of the deck remodel, done the way the best current practice says.
Research and a plan only: **no Higgsfield or Tripo credits spent** (the
captain sets a budget after reading this). Read first: deck-models.md,
deck-style.md, deck-pipeline.md, bridge-redesign.md (sections 8-9: the
chair pilots, the tiles, the bridge slices) and deck-polish.md (slices
1-8). This doc does not repeat them; it says what the field does now,
what we already do, what to change, and the slices.

**The report** (this plan on a phone, with the survey's sheets and
links):
<https://<server>/media/reports/2026/10/deck-remodel-practice-pipeline-slices-89097d56.html>.

## 1. What was checked, and how

- **Tripo:** the official API docs, each page's `.md` form
  (`developers.tripo3d.ai/en/docs/<page>.md`), fetched today: the
  [index](https://developers.tripo3d.ai/llms.txt),
  [models and versions](https://developers.tripo3d.ai/en/docs/models-and-versions),
  [multiview to model, H series](https://developers.tripo3d.ai/en/docs/generation-multiview-to-model/standard),
  [image to model, P series](https://developers.tripo3d.ai/en/docs/generation-image-to-model/p),
  [image to multiview](https://developers.tripo3d.ai/en/docs/generation-image-to-multiview),
  [retopology](https://developers.tripo3d.ai/en/docs/mesh-decimate),
  [smart UV](https://developers.tripo3d.ai/en/docs/mesh-uv),
  [segmentation](https://developers.tripo3d.ai/en/docs/mesh-segment),
  [convert](https://developers.tripo3d.ai/en/docs/models-convert),
  [billing](https://developers.tripo3d.ai/en/docs/billing),
  [changelog](https://developers.tripo3d.ai/en/docs/changelog),
  [CLI](https://developers.tripo3d.ai/en/docs/cli) and the
  [price list](https://developers.tripo3d.ai/en/pricing).
- **Higgsfield:** its public API docs
  ([docs.higgsfield.ai](https://docs.higgsfield.ai/docs/llms.txt),
  [billing and retention](https://docs.higgsfield.ai/docs/concepts/billing-and-retention.md))
  do **not** document the 3D jobs, and the CLI's
  [MODELS.md](https://github.com/higgsfield-ai/cli/blob/main/MODELS.md)
  lists only the generic ones (`image_to_3d`, `multi_image_to_3d`,
  `tripo_3d`, `sam_3_3d`, `3d_rigging`). So every Higgsfield model name,
  parameter and price below is from the installed CLI (higgsfield 1.2.2,
  built 2026-10-16): `higgsfield model get <job_type>` and `higgsfield
  generate cost`, which estimates and spends nothing. Balance today:
  **748.25 credits** (plus plan).
- **three.js and delivery:** three's docs
  ([KTX2Loader](https://threejs.org/docs/pages/KTX2Loader.html),
  [BatchedMesh](https://threejs.org/docs/pages/BatchedMesh.html),
  [PMREMGenerator](https://threejs.org/docs/pages/PMREMGenerator.html)),
  its `src/constants.js` (the tone mappers), Khronos'
  [KTX artist guide](https://github.com/KhronosGroup/3D-Formats-Guidelines/blob/main/KTXArtistGuide.md)
  and [PBR Neutral](https://www.khronos.org/news/press/khronos-pbr-neutral-tone-mapper-released-for-true-to-life-color-rendering-of-3d-products),
  [glTF Transform](https://gltf-transform.dev/cli),
  [meshoptimizer's gltfpack](https://meshoptimizer.org/gltf/),
  [Blender's baking manual](https://docs.blender.org/manual/en/latest/render/cycles/baking.html).
- **How people work with an agent** (blogs, October 2026; practice, not
  specs): [Claude Code and three.js for browser games](https://gamesbyai.win/guides/threejs-with-ai-agents/)
  (2026-10-02), [100 three.js tips](https://www.utsubo.com/blog/threejs-best-practices-100-tips)
  (September 2026), [Tripo for game assets with the CLI skill](https://sunoboard.com/blog/tripo3d-game-assets-claude-code)
  (2026-10-09), [Opus 5.5 and the Higgsfield MCP](https://www.developersdigest.tech/blog/claude-opus-5-5-3d-world-higgsfield-mcp)
  (2026-10-05: an overview, no settings in it).
- **Ours:** the five design docs, deck.html's renderer block, the
  survey's 32 contact sheets (deck-polish's report) and La Forge's memory
  report (0.295.2). No deckshots run was needed: the survey is from
  0.291.2, and slices 1-4, 6 and 7 since are each measured in
  deck-polish.md section 5.

## 2. The practices that matter for us, against what we do

| practice (source) | what we do | change? |
|---|---|---|
| **Inputs for image-to-3D**: one subject, plain light-grey ground, even diffuse light, no hard shadows, no chrome or glass, the subject 70-85% of the frame, 2-4 views (Tripo's help pages, via search: the pages refuse a fetch, 403) | four straight views (front, left, back, right) on Seedream 5.0 Flash, 1:1 2k, grey ground, each next view referencing the ones before (8c, slice 4) | **keep**; add the frame and the material lines (section 3) |
| **Multiview from one image**: Tripo's `POST /v3/generation/image-to-multiview` makes the four views from one front, and `multiview-to-model` takes its task id directly | Seedream by hand, four prompts | **try once** (10 Tripo credits): views made by the model that reads them may agree better |
| **De-lit textures**: `delight` (default true) removes baked light, but only texture model `v3.5-20260815` reads it; `texture_version` pins it | the API pilot (8e) set it; **Higgsfield's H3.1 jobs have no `delight`, `texture_version` or `smart_low_poly`** (`model get`, CLI 1.2.2); its P2 job has `delight` and `texture_version` | for a hero prop where albedo matters, Higgsfield's P2 or Tripo's API; else H3.1 and our palette pull |
| **The face budget asked for up front**: `face_limit`; `smart_low_poly` fixes it to 500-20,000 triangles; P1 50-20,000, P2 48-50,000 (25,000 quads) | `face_limit` 0.8 x the budget (it overshoots: 6000 asked, 7,212 back) | keep |
| **Quads**: `quad` forces FBX out and needs a convert back | triangles (three draws triangles; quads only help a sculptor) | no |
| **Texture size**: `texture_quality` standard / detailed / extreme (8K) | standard (2048² measured in 8b); every prop is baked into the room's 1024² atlas, where detailed (4096²) looked the same (8e) | keep standard |
| **Segmentation** (`/mesh/segment` 40, smart segment 55-85; `generate_parts` refuses `texture`) | faces picked by height and radius in Blender for the pedestals | no: a Blender selection is free and exact for our shapes |
| **Tripo's retopology** (`/mesh/decimate` v3.0, 35) and Smart UV (20) | tried (8e B): 25 bodies, open; our weld, decimate and bake wins | no |
| **Blender clean-up**: weld, decimate, one UV set, bake to an atlas (gltf-transform / Blender docs) | `import_pack`: weld (1e-5 m), decimate, consistent normals, bake every prop of a room into one 1024² atlas, ORM with AO (deck-pipeline.md) | keep |
| **meshopt over Draco** for the web: faster decode, glTF Transform's default (utsubo, glTF Transform) | meshopt since 0.242.1 (~17 B a triangle) | keep |
| **GPU-compressed textures (KTX2 / Basis)**: a 1024² RGBA8 map with mips is ~5.6 MB of GPU memory however small its webp; ETC1S for base colour, UASTC for normal and ORM (Khronos' guide) | **webp atlases**, decoded to RGBA8 on the GPU: three maps a room type, every type seen kept | **yes, first** (slice 1) |
| **Draw calls on a phone**: ~100-120 a frame as a working budget (utsubo; gamesbyai's `MAX_CALLS = 120`); merge statics, instance repeats, `BatchedMesh` for many geometries in one material | deck 8 merged per material; the bridge 59-209 a view; **generated rooms 400-510 in a view** (deck-pipeline.md, 0.243.0: deck 12's sickbay 510, quarters 431, mess 419) | **yes** (slice 2) |
| **Baked light**: lightmaps and AO in a second UV set are free at run time (utsubo; Blender baking) | AO per prop in the atlas; the floors' occlusion baked in code (0.251.0); no lightmaps: graphics low has no GTAO | **a pilot** (slice 8) |
| **Environment**: one PMREM for ambient and reflections | `RoomEnvironment` at 0.35 for the whole ship; the pond its own (0.297.1) | keep; a room's own only where a mirror shows it |
| **Colour management**: sRGB output, colour maps sRGB, data maps linear | `outputColorSpace` sRGB, `canvasTex` sRGB, the atlases from glTF (the loader sets them) | keep |
| **Tone mapping**: ACES skews bright orange toward yellow-white and cannot reach saturated yellows; AgX keeps hue into the highlights; Khronos PBR Neutral keeps base colours (Khronos, three's forum overview) | `ACESFilmicToneMapping`, exposure 0.9 | **A/B it** (slice 3): LCARS is saturated orange, peach and lilac |
| **LOD** | dressing culled past 4 m on low; the rooms are small | no new LOD |
| **Pixel ratio** capped (utsubo: 2) | 1.5, stepping to 1 when slow | keep |
| **Shadows**: few casters, drawn once | four spots, redrawn only on a change (deck-models.md slice 2) | keep |
| **The agent loop**: count, don't time, on a box without a GPU; screenshots from a real browser (SwiftShader); `renderer.info` calls, triangles, geometries, textures stable over restarts (gamesbyai) | deckshots (calls, triangles, looks at a phone's size), deckmem `--check` (WebGL memory, live objects, loops), an HTML report a slice, main beside the branch | keep; add a calls budget that fails (slice 2) |

## 3. The pipeline, as it should run from here

Unchanged where it works (deck-pipeline.md's five steps, `import_pack`'s
weld and bake, the room's one atlas). Changed:

1. **Ship KTX2, keep webp as the fallback** (slice 1). The cleaner
   (`deck-model-assets.mjs`) writes `<room>_base.ktx2` (ETC1S, `--clevel
   4 --qlevel 255`), `_norm.ktx2` and `_orm.ktx2` (UASTC, quality 4, RDO
   0.5, zstd 22, the normal map `--assign_oetf linear`), mipmapped, beside
   the webp; the page loads them with `KTX2Loader` (already in our three
   bundle) and Basis' transcoder (vendored as the meshopt decoder is),
   and falls back to the webp when either fails. Needs KTX-Software's
   `toktx` in the build cache (a binary, like the npm packages there).
2. **Two roads for a generated prop, picked by what it is:**
   - **soft, organic, seen close** (upholstery, plants, a sculpture):
     four Seedream views, then Higgsfield's `tripo_h3_1_multiview_to_3d`
     (9 credits, `face_limit` 0.8 x budget, PBR, texture standard) and
     our fit and palette pull. Where the albedo must be clean (light
     leather, painted metal), Higgsfield's `tripo_p2_image_to_3d` with
     `texture_version v3.5-20260815`, `delight true` (34 credits, one
     image) or Tripo's API (H3.1 multiview + smart low-poly, 40 API
     credits; ships only on a paid account, bridge-redesign.md section 9);
   - **hard-edged, fitted to the room** (consoles, rails, cabinets,
     beds, tables): scripted in Blender (`common.py`). The bridge proved
     this: the scripted consoles and rail beat what Tripo would give at
     1.5 k triangles, for 0 credits.
3. **The prompt kit.** A lead line every view shares, kept with the
   model's sources (`<media>/deck-models/<prop>/raw/prompts.txt`):
   *"Product reference for a real-time 3D model: one <object> alone,
   centred, filling 80% of a square frame, level camera at the object's
   middle, long lens, no perspective distortion, on a plain flat 50% grey
   ground with no horizon, soft even overcast light from every side, no
   cast shadow, no reflections, satin not mirror metal, no glass, no
   text, no logos."* Then the view (`straight from the front` / `the
   object's own left side, at exactly 90 degrees` / ...), the palette's
   colours by name and hex, and the earlier views as references. For a
   tile, bridge-redesign 8g's lead ("Seamless tileable texture, edge to
   edge, orthographic straight-on, flat even shadowless lighting...")
   and `tiles.py`. For a concept, deck-polish's (the survey's look as
   the reference, "keep the room, camera and layout").
4. **One script for the generated road** (slice 9): `scripts/deck-models/gen.py
   PROP` reads that folder's prompts, prints `higgsfield generate cost`
   for every step and stops until told `--spend N` (a cap), makes the
   views and the job, downloads the glb (Higgsfield keeps outputs for a
   time only: download at once), and writes `LICENSE.txt`. The fit stays
   per prop (`fit.py`, as slice 4's).
5. **Budgets that fail.** deckshots gains `--max-calls N` (a look over
   it fails the run) and every slice's report gives deckmem `--check` at
   low with the WebGL memory at boot and at the walk's end.

## 4. The rooms that look worst now

After the bridge (bridge-redesign.md section 9, slices 1-5) and the
polish (deck-polish.md slices 1-4, 6, 7), from the survey's sheets
(0.291.2) with each fix since taken off:

1. **Main engineering (deck 36).** The warp core is a white blob from
   the floor to the ceiling (its emissive far over the bloom's
   threshold at high, flat white at low), the consoles near-black
   boxes, the walls a dark grid. The ship's heart, and the room a
   visitor asks for first.
2. **The generated rooms' furniture**, every deck: quarters (a box
   sofa, a slab bed, box shelves, a plain coffee table), the conference
   room (black chairs that read as blobs, a table whose grain shows as
   ripples), the classroom, the observation lounge 7-A. Code-built
   boxes in many materials: they look a generation older than deck 8's
   baked rooms, **and** they are where the 400-510 call views are.
3. **Bare walls** in the same rooms and the gym (deck-polish slice 5,
   not built).
4. **Hydroponics (deck 11).** Pink grow-light bars blown out at high
   and much brighter than anything else, plants in plain black troughs.
5. **Sickbay (deck 8, 12).** White cabinets as flat boxes with black
   faces, beds as white tubs: clean but toy-like next to the bridge.
6. **The turbolift**, the white field in the door's opening
   (deck-polish slice 8, waiting for a look taken mid-ride).

Holding up, as the survey said: the corridors, the concourse, Ten
Forward, the arboretum, stellar cartography, the holodeck, the labs'
consoles, the bridge.

## 5. The memory and the calls today

- **Memory** (deckmem, 0.298.1, graphics low, 393x852 at 3x): boot 353 MB
  of WebGL memory, **389 MB of textures at a walk's end**, peak 585 MB.
  iOS kills a tab at a few hundred MB of WebGL memory (reports put it at
  300-500 MB; Apple publishes no figure:
  [Apple's forum](https://developer.apple.com/forums/thread/741624)).
  The captain's iPhone 14 Pro lost the tab before 0.295.2. Every room
  atlas is three 1024² maps at ~5.6 MB each with mips (~17 MB a room
  type; ten deck-8 glbs alone ~170 MB if all are kept), and the 12
  procedural `texSet`s and ~37 canvases (~40-60 MB, estimated, not
  measured) are RGBA8 too. KTX2 in ETC1S transcodes to ~0.5 byte a
  pixel on a phone, UASTC to ASTC 4x4 at 1 byte: **~4-8x less** for the
  atlases.
- **Calls** (low): the bridge 59-209 a view, deck 8's rooms ~50-350,
  the generated rooms up to 510. The budget elsewhere is ~100-120 on a
  phone. Generated rooms are built from `M.*`/`MX.*` code materials, one
  call each per cell; deck 8's rooms became one atlas call each.

## 6. The slices, ranked

Ranked by what the phone sees per cost: memory first (a dead tab is the
worst look), then calls, then the looks, worst room first. Each is one
engineer's order, shippable alone, with bridge-redesign.md section 6's
rules (a new material is a call; boot within noise; low no heavier),
deckboot and `run.sh --changed`, deckshots main beside the branch at
390x844 (low for the counts, high for the looks), **deckmem `--check` at
low**, and an HTML report. A minor for the first new look, patches after.
Credits are Higgsfield's from `generate cost` today (Seedream 5.0 Flash
0.5 an image at 1k or 2k, Seedream 5.0 Pro 2.5, Z Image 0.15, Tripo H3.1
image or multiview 9 with standard texture, 18 with detailed texture and
geometry, Tripo P2 34-37, Hunyuan3D v3 11, Meshy 7 38); each slice's
estimate includes one re-roll of its images.

| # | slice | rooms | credits | calls | triangles | textures (GPU) |
|---|---|---|---|---|---|---|
| 1 | KTX2 atlases | every room with a glb | 0 | +0 | +0 | **-100 MB or more** at a walk's end |
| 2 | the generated rooms' calls | every generated room | 0 | **≤ 200 a view** | +0 | +0 |
| 3 | tone mapping A/B | all | 0 | +0 | +0 | +0 |
| 4 | main engineering | deck 36 | 1.5-3 | +0 to +1 | ≤ +6 k | ≤ +6 MB (KTX2) |
| 5 | quarters, baked | every quarters | 0-24 | -50 or more | ≤ 15 k a room | +1.5 MB (KTX2 atlas) |
| 6 | bare walls (polish 5) and the turbolift (polish 8) | quarters, obs 7-A, gym, conference, school; the car | 0 | +1 a room | +100 a room | +0 |
| 7 | conference, classroom, mess, baked | those | 0-12 | -30 or more | ≤ 15 k a room | +1.5 MB |
| 8 | lightmap pilot | Ten Forward | 0 | +0 | +0 | +1.5 MB |
| 9 | `gen.py`, the generated road | tooling | 0 | - | - | - |
| 10 | hydroponics and sickbay | deck 11, 8, 12 | 0-12 | +0 | ≤ +5 k | +0 |

1. **KTX2 atlases** (`deck-model-assets.mjs`, `deck.html`'s prop
   library). Section 3.1. Looks the same by eye (the report: each room's
   look, webp beside KTX2, at high, close up on a normal-mapped prop).
   Budgets: calls +0, triangles +0; the wire per room kept under ~600 kB
   (UASTC normals are bigger than webp: if a room goes over, its normal
   map ETC1S, or 512²); boot within noise (the transcoder is a worker,
   ~200-500 kB fetched once, size to be measured); deckmem `--check` at
   low passes and **its textures at a walk's end drop by at least 100
   MB** from 389 (the number that proves the slice). Then the same for
   the bridge's tiles and skylight. Decision: `toktx` installed in the
   build cache.
   **Built** (0.302.5, and the bridge's maps after it): KTX-Software
   4.4.2's `ktx create` (not `toktx`), fetched by `build.sh` into its
   cache and checked by sha1; `build.sh --ktx2 [ROOM ... | maps]` makes
   them from the shipped webps with no Blender. Each room's three maps at
   min(baked, 1024)², mipmapped: base ETC1S (sRGB), normal UASTC (quality
   4, RDO 0.5, zstd 22), **ORM ETC1S**, not UASTC (its baked AO is noise
   UASTC cannot pack: 2.4 MB at 2048² and 7 minutes to encode; the close
   looks of the captain's chair, the conn and the brass vase showed no
   blotching or bleeding). A room over 600 kB steps down: normal map
   ETC1S (the bridge, the ready room), then ORM at half, then normal at
   half. Every room fits: 184-573 kB with its glb. `lcars-ui/deck/atlases.json`
   lists what each has; the page loads a listed room's KTX2 on a phone,
   or anywhere at ≤ 1024² (a desktop keeps Ten Forward's 2048 webp), and
   the webp when a KTX2 fails. The loader is a second vendored module
   (`vendor/ktx2loader-0.186.1.mjs`, 60 kB, `three` external), the
   transcoder three's own (`vendor/basis-0.186.1/`, 527 kB wasm, gzipped);
   **four workers** (one made the boot's 30 maps wait on each other's
   trips through the main thread), the transcoder fetched as the loader is
   made, the workers ended once no KTX2 is in flight. The server serves
   `.ktx2` as `image/ktx2` (C: the deploy rebuilds it). Measured, deckmem
   at low on the iPhone walk: **textures at a walk's end 389.0 to 269.0
   MB**, peak (all GPU) 585 to 465; calls and triangles +0 (26 views; a
   Concourse view that differed rerun twice each: equal). In headless
   Chromium the models land ~60 s after boot against main's 7 (2 s with
   the frame loop held: a software frame takes a second, and each map's
   result waits for one), so **deckshots and deckmem wait up to 180 s**
   for the models (`MODELS_WAIT`); a phone's frames are milliseconds.
   The bridge's maps (the carpet's and the wall's base, normal and
   roughness, the coffer's skylight) are under `maps` in atlases.json, at
   their webp's size, loaded by `deckMap`: written flipped, since they
   load with three's flipY and a KTX2 cannot be flipped. Normals UASTC,
   the rest ETC1S - the skylight too: its smooth panes showed no banding
   at high (the same mean colour in the scene, main and branch), only a
   4x4 block noise with the gradient stretched 4x offline; UASTC would
   have been 821 kB against 196. Textures at a walk's end 268.9 to 261.6
   MB, the bridge's calls and triangles +0. Paused after this (the
   captain, 2026-10-23); the lightmap pilot (slice 8) left for later.
2. **The generated rooms' calls.** Count calls by material in the worst
   looks (deck 12 sickbay starboard, quarters forward, deck 25 mess:
   the `renderBufferDirect` hook from deck-pipeline.md's 0.223.0
   section), then merge what a cell draws per material where it does
   not already, instance what repeats (chairs, bunks, crates), and
   `BatchedMesh` where one material holds many shapes. deckshots'
   `--max-calls` (section 3.5) set at 200 on these looks. Budgets: calls
   ≤ 200 in every generated look, triangles +0, deckmem `--check` passes
   (no new geometry kept a loop). 0 credits.
   **Built** (2026-10-23): `batchDeck` in deck.html, after `buildDeck` -
   a generated deck's cell merges, and each cell's lone mesh of a shared
   material (its ceiling, its light strip), one `BatchedMesh` per
   material and attribute layout, each cell an instance at its own
   transform; the door leaves one more, moved by `setMatrixAt`. Deck 8
   untouched. The six worst looks at low: 491 calls at most to 150,
   triangles equal look for look, the looks at high alike by eye;
   deckmem `--check` at low passes (peak geometries 391 against main's
   612). deckshots gained `--max-calls`, `--calls-by`, `--dump`, and
   console errors in report.json. Open: whether the iPhone's Safari has
   `WEBGL_multi_draw` (without it three.js draws a batch's pieces one by
   one: no worse than before, and no better).
3. **Tone mapping A/B.** ACES (now), AgX and Neutral, each at the
   exposure that gives the corridor's walls the same mean, on eight
   looks (the bridge B and C, the corridor, Ten Forward's bar, the
   concourse, quarters, engineering, the arboretum) at high and low;
   the LCARS panels' oranges measured against their sRGB values. The
   captain picks. +0 everything; a changed mapper also changes the
   bloom's threshold, so slice 1 of the polish's emissive levels are
   rechecked. 0 credits.
   **Applied** (2026-10-23, the captain's pick): `NeutralToneMapping`
   at 1.25 the default (it gives the corridor's walls ACES-at-0.9's
   mean), `?tone=`/`?exposure=` and `__deck.setTone` kept for trying
   others. The glow levels rechecked at high against main (deckshots,
   the bridge, the corridor, Ten Forward, the arboretum, the concourse,
   main engineering): no level changed. The warp core's bands no longer
   bloom to white and its body keeps its blue; Ten Forward's strips and
   the LCARS panels read as before, a little warmer; the bridge's
   skylight glare a touch wider and warmer, left as it is. At low the
   core and the panels are `toneMapped: false` and do not change.
4. **Main engineering.** The warp core: a lathe in code with a
   gradient emissive map under the bloom's threshold but its bands, the
   blue pulse moving up as a uniform (+0 calls, as `blinkMat`), its
   ring frames in `M.trim`; the consoles a scripted Blender prop
   (`engineering.py`: the master systems display's table and the
   wall consoles, sloped, bevelled, the LCARS insets the page's), one
   atlas. Two Seedream concepts from the survey's looks first (1 credit,
   plus one re-roll). Budgets: ≤ 6 k triangles for the core, ≤ 1.5 k a
   console, the room +1 call (the atlas), 1024² KTX2. **1.5-3 credits.**
   **Built** (2026-10-23): two Seedream 5.0 Flash concepts (the core,
   the MSD table; 1 credit, no re-roll, 748.25 to 747.25). `warpCore` in
   deck.html: the column a lathe bulging between its frames, its body a
   blue gradient computed in coreMat's shader (no texture: +0 memory)
   under the threshold, only the bands and the climbing pulse over it;
   ~5 k triangles (the old cylinder and tori ~8 k). `engineering.py`:
   `msd_table` 744 triangles, `wall_console` 792 (one under each wall
   display, new), 76 kB with the webp atlas; its KTX2 (made by
   `build.sh --ktx2` once slice 1 landed) 166 kB with the glb. At
   low: +1 call in every look (57-151 on main, 58-152), +8.8 k
   triangles (the ten consoles); boot within noise; deckmem `--check`
   at low over decks 36 and 12 passes (measured with the webp atlas).
5. **Quarters, baked.** `quarters.py` as deck 8's rooms: the sofa, the
   bed with its headboard, the shelves, the desk and chair, the coffee
   table, the lamp, scripted; one atlas for every quarters cell (the
   type's glb, as `lab` and `sickbay` are shared). The sofa and the bed
   are the soft props: scripted first; if the report shows them as
   blocks, the generated road (four views 2 + H3.1 9 each: **22**, plus
   a re-roll 2). Budgets: ≤ 15 k triangles a room, sofa ≤ 3 k, bed ≤
   3 k, the rest ≤ 1.5 k; calls in its looks down by at least 50 (the
   code furniture's materials replaced by one atlas call); 1024² KTX2
   (+~1.5 MB GPU once for the type); wire ≤ 600 kB. **0-24 credits.**
   **Built** (2026-10-23, no credits: the captain paused the remodel after
   it and ruled out the spend): `scripts/deck-models/quarters.py`,
   `lcars-ui/deck/quarters.glb`, one 1024² atlas for every cabin - the
   bed (1.6 and 1.2: a plinth over a kick, the duvet with its top folded
   back, pillows, a headboard in upholstered channels in a wood frame),
   the sofa and armchair (common.py's measures, rolled arms, legs, a
   warm taupe weave), the nightstand, coffee table, round side table,
   the low cabinet under the screen, the desk (its books and the
   screen's stand in it) and a five-star desk chair, the table and
   floor lamps (the page's lit shade kept over them), the wardrobe and
   the two PADD shelves (lounge.glb's, moved here: a cabin no longer
   loads the lounge's glb). 15 props, 13.3 k triangles: the beds 1652
   and 1276, the sofa 1768, the rest 252-1392. Wire 214 kB glb + 300 kB
   KTX2 (381 kB as webp). At low, the twelve looks of three cabins
   (deck 7's first two, deck 9's first): calls -1 to -9 a look (one +10,
   a neighbour built in deckshots' wait), triangles +2 to +13 k (the
   stand-ins' collapsed ones still counted); boot 39.1 s against 41.9.
   deckmem `--check` at low passes (decks 12 and 3's cabins on the walk):
   boot 281 MB of WebGL memory, textures at a walk's end 273 MB (269
   before), peak 476 MB, nothing growing loop to loop, the forced
   context loss restored.
   **The calls' target (-50) was not reachable**: slice 2 had already
   put the code furniture's materials in one batch per material across
   the deck, so what remained per cabin was a few calls. By eye at high
   the scripted sofa and bed read as furniture, not blocks, and beat
   main's (the report); the generated road (22 credits) is left for
   later. **Taken** (slice 9, 2026-10-30): the sofa and the double bed
   generated, 32 credits with the sofa's re-roll.
6. **Bare walls and the turbolift** (deck-polish.md slices 5 and 8, as
   planned there; the riding look first for 8). 0 credits.
7. **Conference, classroom and mess, baked.** As 5, one glb a type: the
   conference chairs (high-backed, the shape and seam must read in a
   dark leather: the generated road if scripted blocks again, **11-12**),
   the table with an inlay (scripted, the grain from `T.grain` in the
   bake), the classroom's desks, the mess's counters (scripted).
   Budgets as 5. **0-12 credits.**
   **Built** (2026-10-23, 0 credits: the captain paused the remodel
   and spent none): scripted, `conference.py` (`conf_table` 700
   triangles, built at L 6 and stretched by the page; `conf_chair` 908,
   lounge.py's chair re-dressed in an oxblood leather in three channels
   with piping, its shell, arms and pedestal the brushed trim: it reads
   at a phone's distance, so the generated road was not needed),
   `school.py` (four desk tops in the page's cushion colours and wood,
   268 each; the stool 216; the screen's frame 768, its display the
   room's panel kept over it), `mess.py` (table 200, chair 164,
   replicator bay 204, its lit niche kept over it; the messes no longer
   load Ten Forward's 2048 atlas for its tables and tub chairs). The
   biggest rooms' furniture: conference ~11.6 k, classroom ~12.4 k,
   mess ~14.7 k. Wire (atlases.json's, the glb with its KTX2
   atlas): conference 502 kB, school 431, mess 431, under 600 (the
   UASTC normal map most of it; with the webp 135, 118, 92). The three
   atlases loaded as KTX2 in headless Chromium (`atlasVia`). At low, on
   decks 2, 22 and 25 (four looks each): calls 1-6 down a look (most
   156 to 151), triangles 1.6-6.8 k down, boot within noise (38.6 s
   main, 37.7 s branch). **The calls target (-30) is not met, and
   cannot be in these looks:** it was set before slice 2, whose batching
   took them from ~400 calls to at most 156; each room's own cell now
   draws 11-17 calls, nearly all its shell (walls, ceiling, rail, light
   panels), and the furniture's code materials were at most 6 of them.
   Two first-bake faults caught in the looks: a brushed rim lofted as a
   full-width solid capped over the table's wood and the desks' colour
   (now each rim tops out under the top it rings).
   **The normal maps made smaller** (2026-10-29): the three were encoded
   from Blender's PNGs, whose bake noise (under a level, the webp's q90
   smooths it) UASTC's RDO cannot pack: 218-261 kB each for maps nearly
   flat (their relief under 2 degrees at the 99th percentile against a
   flat map). Six more rooms' were UASTC at 5-11 times their webp
   (arboretum, concourse, lounge, sickbay, engineering, lab). All nine
   are ETC1S now, from the start (`NORM_ETC1S` in
   `deck-model-assets.mjs`, so a rebuild keeps it): 2-18 kB each, 1097 to
   68 kB together, the conference 502 to 277 kB on the wire, the school
   431 to 218, the mess 431 to 173. ETC1S drops the sub-degree relief
   (half size UASTC was 13-49 kB and kept some); at high, main beside the
   branch, the conference chair and table, two classroom desks, a mess
   table and the arboretum, lounge and concourse look the same by eye.
   Not changed: Ten Forward (2.4 times its webp) and the bridge's tiles,
   whose relief is real (ETC1S 14 degrees off at the 99th percentile on
   the wall's), nor the base and ORM maps. deckmem `--check` at low
   passes (textures at a walk's end 273.6 MB).
8. **Lightmap pilot, Ten Forward.** The room's shell and its baked
   props exported from the page (three's `GLTFExporter` in headless
   Chromium, the merged static meshes of that room), a second UV set and
   a Cycles diffuse bake of the room's own lights in Blender (direct
   and indirect, no colour: a light-only map), back as `uv2` and
   `lightMap` on the room's merged materials, KTX2 ETC1S 1024². The
   question it answers: does graphics low look grounded without GTAO,
   and what does it cost a room. Budgets: +0 calls, +0 triangles, +1
   texture (~0.7-1.5 MB GPU), boot within noise, the shadows' look kept.
   0 credits. If it wins, a slice a room.
   **Built** (2026-10-29, 0 credits), behind `deck.html?lightmap`
   (`?lightmap=H,E,K` sets the fill and the gain, to compare): the page
   records which triangles of each merged material lie in the room
   (`lmSelect`, at the merge, before a stand-in collapses), and
   `scripts/deck-models/lightmap.py` exports them as drawn with three's
   GLTFExporter (fetched into the build cache, not shipped) in headless
   Chromium - 19 deck materials and the room's glb, 121,892 triangles -
   then `lightmap_bake.py` in Blender welds, smart-unwraps and packs
   them into one 1024² atlas and bakes the four pooled lamps (Cycles
   diffuse, direct and indirect, no colour, 256 samples, 97 s; three's
   decay-1.6 lamps matched at 3.5 m from a measured watt), written as
   `lm_tenforward.ktx2` (ETC1S sRGB, 163 kB), `.bin` (a 16-bit UV per
   corner, 1.4 MB, 359 kB gzipped: `/ui/` now gzips `.bin`) and `.json`
   (each material's count, checked before it is applied). The page puts
   `uv1` on each whole merged buffer (the room's corners in the atlas,
   the rest at its black corner), `lightMap` on the material, takes the
   lamps out of the light pool and the room's fill to 0.4/0.25 with the
   bake at 1.6x (picked by eye from three). Measured at low: calls +0
   (one view of four +1, not explained), triangles +0, one texture of
   1.3 MB, boot within noise (57.2 s main, 54.0-55.8 branch), deckmem
   `--check` passes; but **GPU +15.3 MB** at boot and at a walk's end
   (buffers 92.5 to 106.4 MB: the second UV set over deck-wide merged
   buffers), 8 programs more, heap +27 MB at boot. **Verdict: no win,
   no slice a room.** Low already looked grounded under the furniture
   (the floors' baked occlusion and the contact patches); the bake adds
   warm pools and gradation on the ceiling, beams and walls, and the
   bar's foot, for memory the phone has least of. Kept for later: the
   tool works; a room with its own materials first (+1 call a shared
   material) would cut the buffers to ~1 MB. The report:
   <https://<server>/media/reports/2026/10/lightmap-pilot-ten-forward-deck-remodel-slice-8-f19fd879.html>.
9. **`gen.py`** (section 3.4) and the prompt kit in deck-pipeline.md's
   steps. Built when 5 or 7 first takes the generated road. 0 credits
   to build.
   **Built** (2026-10-30, on the captain's word: credits for the generated
   pieces, a hard cap of 40 for the order): `scripts/deck-models/gen.py`
   (the prop's `raw/prompts.txt` in the media store, every step priced by
   `higgsfield generate cost` with its real parameters before anything is
   spent, `--spend N` a hard cap, each job recorded as pending the moment
   it is made so a stopped run's job is fetched and not paid again, the
   result downloaded at once, `gen.json` and `LICENSE.txt`), `fit.py`
   (Blender: turned, into the stand-in's box, loose wisps dropped),
   `build.sh`'s `generated()` for any room, `scripts/test_gen.py` (a
   stand-in CLI); deck-pipeline.md, "A generated prop". Checked against
   the CLI 1.2.2 itself (`model get`, `generate cost`): the jobs and
   parameters as section 7 had them; H3.1 multiview and image 9 with
   standard texture, 12 with `texture_quality detailed`; Tripo's text to
   3D (`tripo_3d`) 5, 7.5 detailed; Seedream 5.0 Flash 0.5. Two traps of
   the CLI: given no `--prompt` it reads one from a stdin that is not a
   terminal (an image-to-3D job hung on an open one: stdin is /dev/null
   now), and `generate create --json` answers a bare list of job ids.
   **Spent: 37 credits** (1200 before, 1163 after; the subscription's
   reset on 2026-10-29 had taken the 747.25 to 1200):
   - **the sofa, 21** (four views 2, H3.1 multiview 9, then the sides
     and the job again, 10): the first sides came out a second front
     and a second back (both shown the front and the back), and Tripo
     fused them into a two-faced sofa with its cushions heaped in the
     middle. Re-rolled with the end-on look spelt out and the front alone
     as reference (`left_refs`): a true sofa, 1,994 triangles. **Kept.**
   - **the double bed, 11**, its sides written the second way from the
     start: 2,177 triangles, a loose wisp dropped; the narrow bed its
     copy at 1.2 across. **Kept.**
   - **the arboretum's pot plant, 5** (text to 3D): a good plant in
     Blender, but in the deck darker and muddier than the code plant at
     a phone's distance, and 21 pots at 1,200 each is +25 k triangles,
     five times the room's 5 k. **Not kept**: the code plant stays, its
     glb out of the tree (the raw files kept in the media store).
   - **hydroponics' greens, not made**: a bay holds ~200 leaf clumps,
     so the 5 k budget is ~25 triangles a plant, which no generated
     mesh reads as; the crossed cards stay (5 credits not spent).
   Measured against main 0.346.5 (deckshots, 390x844; two deck-7 cabins
   and the arboretum, four looks each): at low, calls +0 in every look,
   the cabins' triangles +0.7 to +1.9 k; the quarters' furniture 14,912
   triangles (13.3 k on main; under 15 k), the sofa 1,994 and the bed
   2,177 (under 3 k each); one 1024² atlas, its wire 598 kB with the KTX2
   (514 on main; under 600 - the cleaner took the ORM map to 512² to keep
   it there); boot within noise (38.5 s, main 37.7). The cabins' sofa
   pillows (the page's, kept over the model) moved 12 cm forward
   (`sofa()`'s `pz`): at -0.18 they were buried in the generated back
   cushions. deckmem `--check` at low (decks 12 and 3's cabins on the
   walk) passes: boot 274 MB of WebGL memory, peak 476 MB, textures at a
   walk's end 272.6 MB (273.6 before), nothing growing loop to loop, the
   lost context restored.
   The report (main beside the branch, close and at a phone's distance,
   the views and the failed first sofa):
   <https://<server>/media/reports/2026/10/deck-remodel-slice-9-the-generated-sofa-and-bed-7055e550.html>.
10. **Hydroponics and sickbay.** The grow lights' emissive under the
    threshold with a magenta wash on the plants from a pooled light (the
    light, not the panel, carries the colour); troughs with a soil top
    and a rim; sickbay's cabinets as a scripted prop (doors, a handle, a
    lit strip) and the biobeds' tubs with a lip and the bed's display.
    Scripted; a generated plant pack (**~11-12**) only if the current
    foliage is judged the weak part. Budgets: ≤ 5 k triangles a room,
    +0 calls (into the sickbay atlas already there).
    **Built** (2026-10-29, 0 credits): hydroponics in code
    (`hydroponics()`): `MX.growLight` a lens at emissive 0.95 under a
    metal housing (was a magenta `glow` at 2.2: blown out at high), and
    a magenta pool spot (`light()`, 6, 4.5 m) a metre over the leaves,
    one a trough, two past 4 m; the trough a stainless body (`M.metal`,
    which the room's pipe already drew: `M.trim` there was its own draw,
    +1 in every look, `--calls-by`), a kick in the soil's dark, a rim of
    four rails, the soil 4 cm under it; the rails, kick and housing plain
    boxes (`sbox`: six rounded ones a trough were +9 k a bay). Sickbay in
    `sickbay.py`: the biobed a tub (one loft out, over the lip, down to
    the pad), a trim band, a sloped readout with the LCARS bars at its
    foot and a sill of them under the head display (baked, +0 calls; the
    page's lit screen stays the one that glows), 1120 to 1292
    triangles; the wall cabinet's black windows frosted panes in frames,
    shelves and jars behind them, a raised panel under, bar handles
    beside the lit strip, no bevels on the door's parts (440 to 640: a
    bay stands a dozen). Wire 398 kB with the KTX2 atlas (382 on main).
    deckshots at low against main (decks 8 and 12 sickbay, hydroponics on
    11 and 26 - deck 8 has no hydroponics bay): calls +0 (a ±1 in a look
    the noise seen before), triangles +1.9 k (deck 8's sickbay), +3.6 k
    (deck 12's), +0.3 k (hydroponics); boot 41.4 and 36.9 s against
    41.5; deckmem `--check` at low over decks 12 and 11 passes (peak 478
    MB, nothing growing). The foliage (three crossed leaf cards) stays
    green under the magenta and reads flat close up: the weak part left,
    the plant pack the captain's to decide. **Tried** (slice 9,
    2026-10-30): the arboretum's pot plant generated and not kept, the
    troughs' greens not made (slice 9's "Built" says why).

11. **Texture memory on a walk** (Number One's order, 2026-10-31): the
    textures held after deckmem's iPhone walk (graphics low, 393x852 at
    3x) under 180 MB, the GPU's peak under 400 MB, with no look changed,
    no slower room entry, no new draw call. **Built** (2026-10-31):
    deckmem `--trace` first, the textures by where they were made (three
    served through a stand-in that hooks `Texture.uuid`; the atlases,
    the bridge's maps and the environment named `atlas:`, `map:`,
    `env:`) and each room's entry timed. Then the cuts: deck 8's floor
    AO an R8 `DataTexture` (one channel of four, every level);
    `releaseAtlases()` at the end of `unloadDeck`, a generated room
    type no placement uses giving back its atlas (deck 8's boot rooms,
    the hull and a patch's glb held); and on low only, the panel pool 6
    readings of 20, the spot shadows 512, the environment's PMREM 128,
    the crew's webps and the rug 512 (`lowSize`; `applyGfx` puts each
    back on a change of level). Measured (headless, software GL, one
    loop before, three after):

    | at the loop's end, MB | before | after |
    |---|---|---|
    | canvases (the panel pool, labels, the rug) | 102.5 | 59.8 |
    | room atlases | 51.0 | 40.0 |
    | procedural texSets | 36.3 | 36.3 |
    | shadow maps | 32.0 | 8.0 |
    | crew | 24.3 | 3.0 |
    | floor AO | 10.2 | 2.6 |
    | environment | 6.0 | 1.5 |
    | **all textures** | **272.6** | **167.5** |

    The GPU's peak (deck 12's end) 469.6 to 373.8 MB, the boot 274 to
    205; every loop ends at 167.5, `--check` passes (the living crew's
    bone textures, made the first frame a person is drawn, now counted
    apart from a leak). Room entries: median 4991 to 4515 ms, p90 9840
    to 10342 (25 entries before, 75 after: the same within the noise).
    deckshots at low and high, main beside the branch: the same
    pictures (a walking crewman's stride apart); at low calls down 1 to
    11 a look (6 panel materials batch into fewer draws than 20),
    triangles within 0.01% (high counts only the composer's last pass).
    The texSets are left whole (halving them on low shows). An iPhone
    holds the KTX2 atlases as ETC2, half of headless's RGBA8, so the
    win there is mostly the canvases'. A graphics readout with
    `WEBGL_multi_draw` and the texture bytes: slice 12. The report:
    <https://<server>/media/reports/2026/11/deck-remodel-slice-11-texture-memory-on-a-walk-46772515.html>.
12. **The calls on a phone** (Number One's order, 2026-10-31): a readout
    the captain's iPhone can answer with, then the bridge's worst looks on
    low (59-209 calls a look against a phone's ~120), with no look
    changed. **Built** (2026-10-31):
    - **The readout.** A tap on the fps line, or `?stats` in the URL, adds
      a line under it (on a phone, under the hand's slots, where the
      buttons leave it legible): the level and pixel ratio, the last
      frame's calls and triangles (every pass: `renderer.info` reset by
      hand at the frame's start while it is shown), the textures three
      holds and the bytes of those the deck can find (an estimate from
      each image's size and format), and `multi_draw yes|NO`. Nothing is
      computed while it is off. Headless Chromium says yes.
    - **Measured first.** deckshots `--calls-by` and a dump of every draw
      of the bridge's aft look (yaw pi, 187 calls): ~45 were the deck's
      merges a material (drawn in every look), ~15 the crew, and ~100
      the rooms aft of the bridge, behind its closed doors, which only
      frustum culling stands in front of. Of those, what repeated: 22 door
      leaves (one material, two meshes a door), 11 door names (a canvas
      and a material each), the ready room's six fish (a material each),
      the concourse's hologram (seven meshes of one material), the
      planters' four soils and the specimens' glows (a material each).
    - **The cuts.** Deck 8's doors outside the wings' cells in one
      `BatchedMesh` (`batchDoors`, slice 2's door batch made a function);
      its door names on one atlas (`nameBootPlates`; mergeStatic draws
      them in one call); the fish one `InstancedMesh`, their colours the
      instances'; the hologram one mesh (additive, no depth written: the
      order never showed; its normals baked by each part's plain 3x3, as
      the shader read them - the old and new drawn side by side at five
      poses differ by at most 1/255 but for 3 edge pixels); one soil
      material, one specimen glow a colour.
    - **Numbers** (deckshots, low, 390x844 at 3x, main beside the branch):
      the 48 looks 4796 to 4495 calls; the bridge 58/60/187/56 to
      58/58/146/55; the corridor's worst 147 to 152 (its crew nearer the
      camera) and 137 to 117; the ready room's 132 to 106, Ten Forward's
      118 to 99, the concourse's 200 to 171, the wing lab's 230 to 205.
      Triangles equal look for look but where the walking crew, the
      turning hologram, the asteroids or the plants were elsewhere (a
      pixel diff of every pair, and the large ones seen). Boot 36.7 s to
      36.4. High: the same pictures (the same causes). deckmem `--check`
      on low passes, every loop ending at 168.2 MB of textures (slice 11:
      167.5; the names' atlas filled to whole rows), the peak 374.7.
    - **Not reached:** the bridge's aft look is still 146, over a phone's
      ~120. What is left there is not repeated: it is the rooms aft of a
      closed door. A cull of them while the player is on the bridge and
      both its doors are shut (the wings' `wingCells` rule, made for the
      bridge) would take ~70 more, and is a slice of its own.
    - **Only a real iPhone can tell** whether Safari has
      `WEBGL_multi_draw` (`?stats`); without it every `BatchedMesh` - the
      generated decks' and now deck 8's doors - draws its pieces one call
      each, and the phone's real counts are above these.
    The report:
    <https://<server>/media/reports/2026/11/deck-remodel-slice-12-the-calls-on-a-phone-b3fd4e76.html>.
13. **The rooms aft of a shut bridge** (Number One's order, 2026-10-31):
    while the player is on the bridge and its doors are shut, the rooms
    aft of it are not drawn, and draw again in the frame a door starts to
    part or the player steps out; the crew, the bridge, the hull, the
    stars and the skylight left alone. **Built** (2026-11-01):
    - **What is hidden** (`aftObjects`): every object of the scene wholly
      aft of the bridge's bulkhead (`AFT_Z`), inside the deck, and under
      the corridor's roof slab (`AFT_Y`) - never the shell, space, a crew
      member (their models and instanced parts), the player, pads, an
      architect's patch, the wings' cells, a light, or a group holding
      one. The roof's limit is a sight line: the drum is open above the
      corridor's mouth, and two slits beside the bulkhead over its door
      see across the corridor's roof to the arboretum's forward wall, 18 m
      aft (the first pair on low showed it gone; a raycast through the
      slit found it). The list is cached, made again when the scene's
      children change in number.
    - **When** (`aftHidden`): deck 8, not on the map, not mid-transport,
      not in XR, not on a frame that redraws the shadow maps, the player
      forward of z -28.05 (the doorway), and every door within the drum
      at rest shut - the corridor's and both lifts' (one parting, or a
      lift's opening, draws everything: the safe side).
    - **How**: hidden for the frame's main render only (`aftHide`, then
      `aftShow` in a `finally`), not set for good as `wingCells` does:
      the frame's own logic sets these objects' visibility too (the
      arboretum's plants, the pads, a stand-in as its model lands), and a
      lasting hide would fight it. Nothing is left to undo on a deck
      change, a transport or a door.
    - **Numbers** (deckshots, low, 390x844 at 3x, main beside the branch,
      both with the drum's doors shut and the two walkers sent to the
      corridor's far end by `--eval`; without it the look catches a door
      open, where drawing aft is right): the bridge's aft look **124 to
      65 calls** (triangles 870 k to 614 k, its picture identical); the
      other three 58/58/55 to 55/56/52; every look off the bridge equal
      within one call (the crew) and equal triangles; the 52 looks 4959
      to 4887. Four looks added for the doorway: the door open, in the
      doorway, a step out (aft and forward) - 134/134/131/91 to
      135/133/128/91, the cull off in each. Every pair's pixel diff, the
      large ones seen: the viewscreen, the asteroid, the pond, the plants,
      the wing lab's dome, the nebula and the walkers (and a side door a
      walker had opened), never a room missing. Boot 37.9 s to 40.0 (a
      loaded box; the cull's cost is a list walk a frame). High (its counters
      see only the composer's last pass, so pictures only): the bridge's
      four looks 0.15/0.05/0.0/0.06%; elsewhere the hologram, the asteroids
      and high's grain (3.4% in deck 12's sickbay too, where the cull
      never runs). deckmem `--check` on low passes: 168.2 MB of textures
      at every loop's end, the peak 374.7, as slice 12.
    - deckboot.js's `aftCulling`: hidden behind the shut door, drawn when
      it parts, in the doorway, in the corridor, in Ten Forward and on a
      shadow frame.
    The report:
    <https://<server>/media/reports/2026/11/deck-remodel-slice-13-the-cull-aft-of-the-bridge-2c487621.html>.

14. **Texture memory, round 2** (Number One's order, 2026-11-01): what
    costs no look out of low's two big buckets on a walk, the texSets
    (36.3 MB) and the canvases (60.6 MB). **Built** (2026-11-01):
    - **texSets** (`greyTex`): a set's tone and roughness were two RGBA
      canvases, 8 bytes a texel for 2 of information. They are now one
      `DataTexture`, the tone in red and the roughness in green (the
      channel three's roughness map reads), RG8, or R8 for a set with no
      roughness: the set's `map` and `roughnessMap` are the one texture.
      The map chunk reads it as grey under `GREY_MAP`
      (`diffuseColor.rgb *= sampledDiffuseColor.rrr`), a define put in
      by a hook (`hookShader`, so it composes with the cove's); the hook
      is added from `Material.prototype.onBeforeRender`, which three calls
      before it looks up the program, so a plain `.clone()` given a set's
      maps (the bridge's wall) is caught too. The same bytes, filtering
      and mips as before; rows written bottom up (a DataTexture has no
      flipY). The normal maps are left RGBA. A map swapped later for a
      colour one (bridgeTiles' KTX2 carpet and wall, over the set's) drops
      the hook again, its key leaving the program's: the first build kept
      it, and the bridge's maroon carpet and warm wall were read grey -
      seen in the pairs at the >4 level (28% of the bridge's forward look),
      not at >24; fixed, and the bridge and corridor shot again, main and
      branch under one watch (the night watch is the clock's): low at most
      0.25% over 24, high's bridge edges and its ring's bloom.
    - **Numbers** (deckmem `--trace`, low, 393x852, main beside the branch):

      | at the walk's end    | main     | branch   |
      |----------------------|----------|----------|
      | texSets              | 36.3 MB (34) | 18.5 MB (23) |
      | canvases             | 60.6     | 60.6     |
      | atlases              | 40.0     | 40.0     |
      | GL, unnamed          | 8.0      | 7.3      |
      | the rest (shadows 8, crew 3, AO, sky, ...) | 23.3 | 23.3 |
      | all textures         | 168.2    | 149.7    |
      | GPU in all           | 261.7    | 243.2    |
      | textures at boot     | 134.1    | 115.6    |
      | GPU peak             | 368.8    | 356.2    |
      | programs (boot / end)| 57 / 69  | 60 / 72  |

      deckmem `--check` passes (3 loops, every end 149.7 MB; after the
      fix above again, 149.8). Three programs more, the GREY_MAP
      variants; no draw call more (deckshots low: the
      48 looks 4488 to 4496, each within one call, the crew). Room entry
      median 4604 ms, p90 9556 (slice 11: 4515 / 10342). Every pair's
      pixel diff, the large ones seen: the hologram, the plants, the
      walkers and the viewscreen, never a texture. High (pictures only:
      its counters see the composer's last pass) the same causes, the
      hologram (27%) and the grass.
    - **The other questions, answered:** every mip level is needed (the
      tiles are minified across a room; without them they alias); the
      sets held at the walk's end are deck 8's, where it ends; no two
      are the same (the panel and the bridge's panel differ by the
      reveal); every set uploaded is drawn (23 textures).
    - **Canvases: nothing without a look change.** At the walk's end the
      60.6 MB are all deck 8's: the panel pool and consoles, 11 1024x512
      at 2.67 MB (6 pooled readings, the bridge's 4 consoles, the ready
      room's PADD); the label atlases, 2 at 4 MB; corridorDress's 3+3+2;
      the door names' atlas, 2; a painting, 1.7. All of it is text read up
      close, mips needed; anything smaller is a resolution cut, which
      shows. Letting go of deck 8's canvases on another deck would lower
      only the peak, at a re-upload on the way back.
    - **Offered, not done:** the normal maps as RG8 with z rebuilt in the
      shader, ~7 MB of their ~14.7, the pixels moving a level or two (z
      quantised, the mips averaged otherwise): a slice of its own if
      wanted.
    The report:
    <https://<server>/media/reports/2026/11/deck-remodel-slice-14-texture-memory-round-2-1608d193.html>.

15. **The calls on low, round 2** (Number One's order, 2026-11-01):
    every one of deckshots' 52 low looks under a phone's ~120 calls, or
    the numbers that say why not; no look changed. **Built**
    (2026-11-01), three cuts, all in deck.html:
    - **Colour families** (`famKey`, `mergeFamily` in `mergeStatic`):
      M's materials that differ by their colour alone (the carpets on one
      texture set, the pebble fabrics and leathers, the glows, ashlar,
      foliage) merged as one, in a copy of the first with the colour white
      and each member's linear colour in its vertices: diffuse x vColor is
      1 x c, the same pixels. Not for a transparent, hooked, dressed or
      attribute-carrying material, one whose maps change later
      (`userData.ownMaps`, bridgeTiles' carpet and wall), or under
      `?lightmap`. ~5 calls a deck 8 look.
    - **The wings' cells batched** at boot as a generated deck's
      (`batchDeck(wingCells, doors)`), their doors with them: the cells'
      39 door leaves and their walls had been a mesh each. Wing lab 3,
      205 to 148. An architect patch can no longer lift a code-built prop
      out of a wing street (`propLift` refuses a batched corridor, as on
      the generated decks).
    - **Rooms behind shut doors** (`roomRects`, `roomsHidden`, `roomHide`,
      `roomShow`), slice 13's aft rule made for every room of deck 8: a
      room (a named zone's rect of 6 m² or more, not the corridor's, the
      concourse's or a lift's) whose every door is shut, with the eye
      outside it, is not drawn by the main render, put back the moment it
      ends; never on a shadow frame, the map, a transition or XR. Taken:
      what lies wholly inside one of its rects, under the corridor's roof,
      by aftObjects' exclusions (the crew, pads, pins, patches, lights),
      and a merge of a material found only in rooms (`roomTag`), taken
      while every one of its rooms is. A wall is never inside a room's
      floor rect, so the corridor's face of it stays. Tried first and
      dropped: deck 8's merges split by room - a room's share apart from
      the corridor's is a call more wherever both are drawn (a room's own
      look, a door open; the bridge's aft view 132 to 144), and the shared
      rest is drawn anyway. With tags, no material costs more than on main.
    - **Numbers** (deckshots low, 393x852 at 3x, the bridge's drum shut
      and the walkers away, slice 13's four doorway views; main beside
      the branch, calls a look):

      | | main | branch |
      |---|---|---|
      | the 52 looks' calls | 4862 | 4332 |
      | looks over 120 | 11 | 6 |
      | the worst | 205 (wing lab 3) | 142 (concourse 0) |
      | corridor 0 / 2 | 124 / 123 | 101 / 112 |
      | sickbay 0 / 3 | 126 / 129 | 95 / 94 |
      | bridge, door open / out aft | 134 / 132 | 105 / 123 |

      Boot 36.6 s to 37.7 s (the same within a run's spread).
    - **The six still over, and why:** concourse 0 (142: the crew's
      skinned meshes 24, the screens' canvases 31, custom shaders 19, the
      models 57), wing lab 3 (136: deck 8's shared merges and canvases
      seen down the wing), deck 12's sickbay 3 and corridor 3 (141, 122:
      81 and 69 of a generated deck's cell meshes no batch takes, the
      canvases and shader materials), the bridge's doorway and aft views
      (121, 123: a door open, so no cull; the crew 24-28). What is left
      is one call a canvas, a skinned walker's parts, a model's
      materials: an atlas of the canvases, the crew instanced, or the
      models' materials merged - each a slice of its own.
    - Every pair's pixel diff (over 24 and over 4 of 255) looked at, low
      and high (high: pictures only, its counters see the composer's last
      pass): the hologram, the black hole's disc, the planet, the water,
      the grass and leaves in the air, the walkers and a door they open,
      high's grain; never a surface the cuts touch.
    - **Memory** (deckmem `--check`, low, 3 loops): passes. The walk's end
      244.3 MB GPU (main 243.2), the peak 357.2 (356.2), 36 textures more
      (179 to 143: the batches' small data textures), programs 73 (72),
      room entry median 4746 ms, p90 9590 (4668, 9542). Its first run
      failed, textures rising 173 to 177 between loops: no leak, but a
      culled room's textures (three KTX2 maps, the pond's canvas) first
      uploaded when a door parted on loop 2. They are now uploaded when
      the room's list is made (`roomWarm`, `renderer.initTexture`), as
      main's first frame does: 177, 177, 179 (the crew's bones).
    The report:
    <https://<server>/media/reports/2026/11/deck-remodel-slice-15-the-calls-on-low-round-2-77d5754e.html>.
16. **A generated deck's leftovers, and the sofa** (Number One's order,
    2026-11-01): the cell meshes no batch took on a generated deck, and
    slice 9's sofa a shade greyer than the cabins' taupe; no look changed,
    no credits. **Built** (2026-11-01):
    - **What escaped the batch** (a dump of one frame's draws of deck 12's
      sickbay look 3, 141 calls): of its 82 cell draws outside a batch,
      ~26 were floors - each corridor cell's floor occlusion is its own
      atlas (bakeAO), so its carpet a clone of its own, a material no
      other cell shares - and ~30 label canvases: each cell's door names'
      and section numbers' atlases, and a lift door's plate. The rest are
      a cell's only mesh of a material (brass, bark, the light strip: one
      call either way), a door frame added after its cell was merged
      (~10), shader planes (6), stand-ins.
    - **The cut** (`packCells`, called by `batchDeck`): each kind packed
      onto one texture for the deck, the cells' own copied whole, texel
      for texel, onto shelves; the meshes' UVs moved to their place there
      (an `aoUv` of (0, 0), off every floor, to the middle of its cell's
      white corner), one material for all - the floors' one clone a floor
      material, the labels' one a colour - which the batch then takes. A
      label redrawn (a room renamed) draws on the packed canvas
      (`atlas().move`); a lift's plate is an atlas of one. The packs go
      with the deck (`dropCell`). Deck 8's wings, batched the same way,
      are packed too.
    - **Numbers** (deckshots low, 390x844 at 3x, the drum shut and the
      walkers away, main beside the branch; a deck 7 cabin added):

      | | main | branch |
      |---|---|---|
      | the 56 looks' calls | 4643 | 4456 |
      | deck 12 sickbay 0 / 2 / 3 | 100 / 62 / 141 | 88 / 58 / 93 |
      | deck 12 corridor 0 / 1 / 3 | 101 / 57 / 123 | 84 / 55 / 85 |
      | deck 7 cabin 0 / 3 | 90 / 140 | 79 / 98 |
      | wing lab 3 | 134 | 131 |

      Triangles equal in every look on a generated deck; every pair's
      pixel diff there 0.0% over 24 (at most 0.03% over 4). Elsewhere the
      walkers, the black hole's disc, the plants. High (pictures only):
      grain at the >4 level, the same causes; the bridge's views differed
      by the night watch (the clock's: main shot by night, the branch by
      day), and were shot again with it held. Boot 39.6 s to 39.2.
    - **Memory** (deckmem `--check`, low, 3 loops): passes; the walk's end
      244.3 MB GPU as slice 15, textures 180/180/182 (the crew's bones);
      the peak 374 MB (slice 15: 357.2) - a packed label canvas is
      uploaded whole the first time any of it is drawn, where a cell's was
      uploaded as the cell came into view; median room entry 4904 ms.
    - **The sofa** (`pull_fabric` in quarters.py, as bridge.py's
      pull_leather): a Hue/Saturation node before the generated sofa's
      base colour, set from its texels' means in linear light (hue 0.036
      to 0.056, saturation x1.26, value x1.40, to `cabin_fabric`), which
      the bake carries into the atlas. The quarters' wire 588 kB (cap
      600). On low and high the cabin's look 3 differs on the sofa alone
      (over 4: 17-18%, over 24: 0.3% at most).
    - **Left over 120 on low:** the concourse's 0 (141), the wing lab's 3
      (131) - canvases, the crew, the models (slice 15's list).
    The report:
    <https://<server>/media/reports/2026/11/deck-remodel-slice-16-a-generated-deck-s-leftove-95be19f7.html>.
17. **The screens' canvases on pages** (Number One's night program of
    17, 18 and 19, from the captain's order of 2026-11-24; no look
    changed, no credits). **Built** (2026-11-24):
    - **What escaped** (one frame's draws on low, main, concourse 0, the
      drum shut and the walkers away): 29 of its 153 calls were opaque
      canvases, each a material and so a call of its own - the six
      pooled readings 8 times (deck 8's merge and the wings' batch each
      drew them), 10 bridge consoles seen down the corridor, 2
      directories, 4 door-plate and section-number atlases, slice 16's 2
      packs, signs, the lift panel. Wing lab 3: 17 draws of the readings
      alone, one in each cell's merge.
    - **The cut**: a *page* is one canvas texture and one material
      holding many canvases, each copied texel for texel onto its tile,
      its meshes' UVs moved there, so the merges and the batches draw a
      page in one call. The panel pool's readings are tiles of pages of
      six, 2048 x 1536 (low has one; high's twenty four); a reading's
      material keeps a clone of the page's texture offset to its tile, so
      a mesh left unmerged still shows it, and `tileBake` (finishCell,
      mergeStatic) moves a mesh onto the page's material. Deck 8's own
      static canvases (`packScreens`, before mergeStatic: opaque
      MeshBasic maps alone in their materials, clamped and whole, on
      meshes neither dynamic nor in a cell) are grouped by the material's
      colour and state and by the rooms they lie in (roomHide still takes
      a room's screens behind its shut doors), and packed (`pagePack`, a
      guillotine packer: shelves made three pages of 8.2 M texels for 5.4
      M) onto pages 2048 wide and as tall as they hold; on low that is one
      page, 2048 x 2464. A redraw (a reading, the master systems display,
      a renamed door's plate) draws on its tile (`tileDraw`) and sends
      only that rectangle (`copyTextureToTexture`).
    - **The mips** (what the first build got wrong): a tile 4 texels in
      from its page's edge is off the grid of every mip level from the
      third, and a reading seen across a room sampled up to 66 of 255 off
      its own canvas (its edges and text a texel softer, 1.2% of wing lab
      3 over 4). Tiles now start on a 32-texel grid counted from the left
      and from the bottom (where GL counts), so every level down to the
      fifth is a box average of the canvas's own texels. Every canvas
      packed has a black border (the readings' 31 texels, the consoles'
      15-16, the plates' 4-8), so none needs a gutter: its neighbour's
      edge is black, as the clamp gave (`blackRing`; one without gets a
      stretched edge in a padded slot). A reading drawn from its page and
      from a canvas of its own, 2.5 to 25 m off and turned 60 degrees,
      differs by at most 1 of 255.
    - **Numbers** (deckshots low, 390x844 at 3x, the drum shut and the
      walkers away, the night watch held at day, main beside the branch;
      a deck 7 cabin added):

      | | main | branch |
      |---|---|---|
      | the 56 looks' calls | 4436 | 4039 |
      | looks over 120 | 2 | 1 |
      | the worst | 141 (concourse 0) | 122 (concourse 0) |
      | concourse 0 / wing lab 3 | 141 / 131 | 122 / 109 |
      | corridor 2 | 113 | 101 |
      | the bridge 0 / 1 / 2 / 3 | 54 / 55 / 65 / 51 | 52 / 49 / 58 / 46 |
      | bridge door open / doorway / out aft / out fwd | 108 / 97 / 107 / 89 | 95 / 101 / 88 / 78 |

      Every look fell or held but four, by a call or two (the concourse's
      2, deck 12's corridor 1, a door a walker opened). Triangles differ
      in every look by 2 to 126 (a screen is 2): a page's quads are merged
      deck-wide, so drawn with any of them in view where each screen's
      merge was culled alone; the larger (the bridge's doorway +79723,
      its aft look -18082, corridor 1 -2108) are a walker and a door it
      opens. Pixels: 24 of the 56 pairs differ by at most 0.003% over 24
      (wing lab 3 0.001%, sickbay, deck 12's, deck 7's); every other
      difference was looked at and is the black hole's disc (concourse 2,
      25.9%; the bridge 0, Ten Forward), the hologram (wing lab 2, stellar
      sciences 3), the plants in the air (the arboretum), the walkers, a
      seated one's head and a door they open (the corridors, the bridge,
      the observation lounge 3, the bridge's doorway views), space past
      the windows, the header's saved pill; none on a screen. High (pictures only): the grain at the
      over-4 level everywhere (median 2.0%), and over 24 the same causes
      (the disc's beam sweeping into the concourse's 1 and 3, the doors
      of deck 12's sickbay mid-slide); none on a screen.
    - **Memory** (deckmem `--check`, low, 3 loops): passes; the walk's
      end 248.8 MB GPU (main 244.3), the peak 378.5 (374.0), textures 162
      (181). The 4.5 MB is there from boot: the bridge's consoles share
      the corridor's page (the bridge is no room of roomHide's; it has
      its own cull, of what lies aft of it), so they are sent with the
      first frame that draws any of the page, where main sends a
      console's canvas when the bridge is first seen, and the walk never
      looks at the bridge. After a look round the bridge and down the
      corridor, the canvases on the GPU are 80.7 MB to main's 77.6 (the
      page's slack and canvases main has still not drawn). A page of the
      bridge's own would give that back for a call more on every look
      down the corridor (concourse 0 back to 123). Room entry median
      5620 ms (main 5155).
    - **The architect**: every object of every deck 8 room lifted by a
      patch (`deck.obj(name).move`), main and the branch alike: the same
      1091, no error. None draws a page or a packed canvas (the consoles'
      screens and the plates are code-built, no architect props), so
      nothing it could lift is lost; a lifted or tinted mesh that did
      draw one keeps its moved UVs and the page's material (`tint`
      clones it), so its own picture.
    - **Also**: deckshots fails a run whose page never boots (the first
      build's throw ran on, and the job said passed), the page's errors
      in report.json and on stderr.
    - **Left over 120 on low:** concourse 0 (122): the crew's skinned
      meshes (slice 18), the models' materials (slice 19).
    The report:
    <https://<server>/media/reports/2026/11/deck-remodel-slice-17-the-screens-canvases-on-pa-e4ca75d5.html>.
18. **The crew, one draw a person** (Number One's night program, the
    second of three; no look changed, no credits). **Built** (2026-11-25):
    - **What escaped** (one frame's draws on low, main, concourse 0, the
      crew held): a rigged person was five or six calls - the body (12.5
      k triangles, its uniform painted in its own shader), the eyes, the
      brows, the hair (and a beard, one in five men), each a SkinnedMesh
      of its own on the person's one skeleton and so a call, the brows
      and hair in a material for each tint and style; and the insignia, a
      mesh riding the chest bone. Six walkers in that frame were 30 calls
      (5 insignia, 18 eyes, brows and hair, 6 bodies, a PADD); the
      four views out of the bridge's door 13 to 24 calls of theirs.
    - **The cut**: a body's parts are one pool of vertices (`crewPool`):
      the body, its eyes and brows, every hair style that body wears and
      the insignia of every rank, in one set of buffers sent once (a
      man's 24.2 k vertices, a woman's 42.6 k, 61 bytes each: the
      quantized body read out as float, the weights the same bytes); a
      person's geometry is those buffers with an index of their own
      parts (`crewGeoOf`, one for each combination worn, shared). One
      material (`crewBodyMat`, keyed by body, uniform, tone and hair
      tint) draws each part, by a `part` attribute (a flat varying), as
      its own material did: the eyes' map and gloss, the hair's two maps
      and tint, the insignia's gold, metal and glow; the body keeps every
      line of its shader. The brows and hair were two-sided: each has a
      second copy of its triangles, wound the other way with its normal
      turned (how DoubleSide drew their backs); the body and the insignia
      stay one-sided (the insignia's material is two-sided only on the
      map, where `topSides` turns this one too). The insignia is skinned
      to the chest bone alone, placed by the matrix its mesh rode on,
      its normals carried by that matrix itself, not its normal matrix:
      skinning carries a normal so, and the chest's slimmed inverse bind
      (`slimBody`) is undone only that way (its faces and normals agree
      to 0.006 degrees). Not instancing: three draws no instanced or
      batched skinned mesh, and each person has a pose of their own.
    - **Held**: deckshots' pages for both sides are patched alike
      (scratch only, `crewhold.py`): with `?crewhold` the deck's frame
      ticks the crew with dt 0 at a fixed time, and after boot
      `__crewRun(300, 1/60)` walks them 5 s in fixed steps, crewFrame
      from 0 and Math.random seeded per step, so their places and poses
      depend on the steps alone; then slice 13's shut drum. Main against
      main, concourse 0: 0 pixels over 24, 7 over 4 (one walker's hand).
    - **The first build's fault**: the insignia had a reversed copy as
      the hair has; its material is one-sided off the map, and those
      backs moved its gold up to 28 of 255 on 3 x 3 pixels (concourse
      0, two walkers). One-sided, a rigid badge and the pool's drawn in
      one page from 0.45 m differ in 1 pixel over 4.
    - **Numbers** (deckshots low, 390x844 at 3x, the crew held, the drum
      shut and its walkers away, the night watch held at day, main beside
      the branch; slice 17's looks):

      | | main | branch |
      |---|---|---|
      | the 56 looks' calls | 4072 | 3797 |
      | looks over 120 | 0 | 0 |
      | the worst | 108 (concourse 0) | 107 (wing lab 3) |
      | concourse 0 / wing lab 3 | 108 / 107 | 85 / 107 |
      | corridor 2 | 99 | 76 |
      | the bridge 0 / 1 / 2 / 3 | 52 / 49 / 59 / 46 | 46 / 46 / 58 / 46 |
      | bridge door open / doorway / out aft / out fwd | 95 / 98 / 101 / 78 | 82 / 78 / 77 / 62 |

      Main's concourse 0 is 108, not slice 17's 122: held, its people
      stand 5 s from their posts, not where the walk had them. 24 looks
      fell (by 3 to 24), 31 held, the ready room's 2 rose by one (79 to
      80, +72 triangles, as the bridge's 2 and sickbay's 2 fell by 72: a
      frame's draw, no one of the crew in any of them). Triangles rise in
      the 25 looks with people in them, 1.8 k to 17.5 k: the hair's and
      brows' reversed copies, sent and dropped as back faces before
      rasterising. Pixels: every difference looked at, and none on a
      crew member - the black hole's disc and beam (the concourse, the
      bridge, Ten Forward, the wing lab, the views out of the bridge),
      the holograms (stellar sciences, the corridor's end), the
      arboretum's plants, space past the windows, the ship status clock,
      the header's saved pill, a console's blinking lights, sickbay's
      doors mid-slide; concourse 0 itself 0 over 24 and 5 over 4 (main
      against main: 7). The one figure that moved in the long run, the
      tactical officer's head in the view out forward, matches when the
      four bridge views are shot alone, main twice and the branch (all
      differences left of the figure, at the viewscreen): the hold's own
      drift over 56 looks, not the cut. High (pictures only): the grain
      at the over-4 level everywhere (0.5-3% a look), over 24 the same
      causes; none on the crew.
    - **Memory** (deckmem `--check`, low, 3 loops): passes; the walk's
      end 252.7 MB GPU (slice 17's 248.8), the peak 382.4 (378.5),
      textures equal (154.2); the buffers 93.8 to 97.7: the two pools
      (4.1 MB) and the 22 combinations' indexes (about 2.4, 1.7 of it
      the body's index repeated), less the parts' own geometries. The
      first build failed the check, a geometry and a buffer more at
      every loop's end: a combination was cached for good and sent when
      its first wearer came into view. Now it is freed with its last
      wearer (`crewGeoDrop`: the shared buffers taken off it first, as a
      geometry's dispose deletes every attribute's GL buffer under the
      others' vertex arrays) and sent as it is made (`crewWarm`: one
      triangle behind a camera, clipped, no pixel drawn); the pools
      across the walk then hold 10 and 12 combinations, all sent.
    - **The architect**: every object of every deck 8 room lifted by a
      patch, main and the branch: the same 1091 (the same names), no
      error. The crew are none of `deck.obj`'s objects (placements,
      props, a patch's own), before or after: nothing lost.
    - **Left**: about 1.4 MB of the 3.9 - one index for each hair style,
      the ranks (their pips nest) and the beard as draw ranges of it, 8
      indexes for 22. Over 120 on low: none (held); the models'
      materials are slice 19.
    The report:
    <https://<server>/media/reports/2026/11/deck-remodel-slice-18-the-crew-one-draw-a-person-ca5a866f.html>.
19. **The models' materials** (Number One's night program, the last of
    three; no look changed, no credits). **Built** (2026-11-25):
    - **What "the models" were** (one frame's draws on low, main,
      concourse 0, the crew held, 105 calls in that frame): the rooms'
      glb models are 6 of them, one merge for each room's atlas
      (placeModels), each its own three maps - nothing two have alike
      but the material's code; one call less would need the atlases in
      a texture array, sampled by a hook in every map's chunk (4 calls
      on concourse 0, none on a generated deck). Slice 15's "models 57"
      were the code-built props' materials: deck 8's merges, the wings'
      batch, a cell's own. Of those, 14 were a material drawn twice
      (deck 8's merge and the wings' batch: they are hidden apart,
      slice 15) and the rest materials apart by one property: the
      brushed set (M.grey, M.trim, M.console, M.metal: one texture set,
      metalness 0.35 to 0.85), the glows, the hull and brass. Slice 15's
      families had left out a metalness apart and any member with
      dressing in it, and a cell's merge made none: in the wing lab's
      long look the brushed set was 10 calls (4 of deck 8's merges, 4 of
      the wings' batch, 2 of the lab's own) and the glows 9; on the
      branch (its first build) 3 and 3.
    - **The cut** (`famMatKey`, `famFor`, `famHook`, `famOf`,
      `famPaint`, `mergeFamily`, `finishCell`, `batchDeck`): a family's
      key is now everything but colour *and metalness*. Each vertex of a
      family's merge carries its member's number (`famIdx`, a float: 4
      bytes, where slice 15's colour was 12 and a metalness would have
      been 4 more; a 1-byte attribute is a stride an iPhone's Metal
      cannot take, which ANGLE would copy), and the family's material
      reads the member's colour and metalness from a table by it in the
      vertex shader, multiplied in where three multiplies vertex
      colours, the material's own white and 1: 1 x c and 1 x m, the
      same pixels. A member with dressing joins, its parts at the head
      or tail of the family's merge (dressOrder over the whole family),
      unless the family is in more than two dressing groups. Each family
      has one material for the session, drawn by deck 8's merge and
      every cell's, so a deck's batch takes a family as one material:
      the wings' and a generated deck's batches one call for the brushed
      set and one for the glows, a generated room one merge for each.
      Two rules keep what main did not draw undrawn: a member's
      stand-ins stay in their own material's merge (hidden whole once
      its models land: main sent them, collapsed to a point, in the
      member's merge), and a member wholly aft of the bridge (`aftBox`,
      aftHide's test) makes a family apart, which aftHide still takes
      (the first build drew M.metal's 68 k triangles on the bridge).
      The rooms' glb models are left as they are.
    - **Numbers** (deckshots low, 390x844 at 3x, the crew held, the drum
      shut and its walkers away, the night watch held at day, main
      beside the branch; slice 18's looks):

      | | main | branch |
      |---|---|---|
      | the 56 looks' calls | 3802 | 3461 |
      | looks over 120 | 0 | 0 |
      | the worst | 107 (wing lab 3) | 95 (wing lab 3) |
      | concourse 0 / wing lab 3 | 85 / 107 | 81 / 95 |
      | deck 12 sickbay 0 / corridor 0 | 83 / 91 | 68 / 76 |
      | deck 7 cabin 3 | 94 | 80 |
      | the bridge 0 / 1 / 2 / 3 | 46 / 46 / 59 / 46 | 43 / 43 / 53 / 43 |
      | bridge door open / doorway / out aft / out fwd | 81 / 78 / 77 / 62 | 79 / 74 / 73 / 59 |

      Every look fell, by 2 to 15. Triangles fell in every look, 4.7 k
      to 194 k (deck 8's looks ~152 k, the bridge's 88 k): the stand-ins
      main sent collapsed, now in merges hidden whole. (The corridor's
      look 1 and the bridge's door-open view are a call and 72 triangles
      above the second build's, a frame's draw that came and went in
      slice 18's runs too.) Pixels: every
      difference looked at, and none on a surface the cut touches - the
      black hole's disc and the holograms (the concourse, stellar
      sciences, the wing lab), the planet and the asteroids past the
      windows, the pond's ripples and the arboretum's tree, a console's
      blinking lights, a walker's head (the hold's drift over the long
      run, slice 18); concourse 0 0.016% over 24.
      High (pictures only: its counters see the composer's last pass):
      the grain at the over-4 level in every look (0.4-3%), over 24 the
      same causes as low and the header's saved pill; none on the
      brushed set, the glows or a surface they touch.
    - **Memory** (deckmem `--check`, low, 3 loops): passes; the walk's
      end 249.5 MB GPU (slice 18's, main's: 252.7), the peak 371.4
      (382.4), boot 200.4, textures equal (154.2), the buffers 97.7 to
      94.5: slice 15's 12 bytes of colour a vertex are 4 of number, and
      the stand-ins' own merges are dropped whole. The second build
      (colour and metalness in the vertices, 16 bytes) was 256.6 and
      387.8: the reason for the table. Room entry median 5219 ms (5169).
    - **The architect**: every object of every deck 8 room lifted by a
      patch, main and the branch: the same 1091 (the same names), no
      error. A lifted prop's parts are
      copied from its own meshes in their own materials (propLift), and
      its range in a family's merge zeroed as in any merge: nothing it
      could reach is lost, and nothing it lifts changes look.
    - **The night's tally** (17, 18 and 19, deckshots low, 390x844 at
      3x; 0.423.17's figures are slice 17's main, the crew walking; 18
      and 19 were measured with the crew held, so the steps are each
      slice's own pair: 17 4436 to 4039, 18 4072 to 3797, 19 3802 to
      3461 - 1013 calls in all):

      | | 0.423.17 | slice 19 |
      |---|---|---|
      | the 56 looks' calls | 4436 | 3461 |
      | looks over 120 | 2 | 0 |
      | the worst | 141 (concourse 0) | 95 (wing lab 3) |
      | concourse 0 / wing lab 3 | 141 / 131 | 81 / 95 |
      | bridge door open / doorway / out aft / out fwd | 108 / 97 / 107 / 89 | 79 / 74 / 73 / 59 |
      | the walk's end / the peak (deckmem, low) | 244.3 / 374.0 MB | 249.5 / 371.4 MB |

      The bridge's doorway views, 97-108 with a door open on 0.423.17,
      are 59-79: the crew one draw a person (18) and the families (19).
      The walk's end is 5.2 MB over 0.423.17's (17's pages +4.5, 18's
      pools +3.9, 19 -3.2), the peak 2.6 under.
    - **Left open across the night** (each a slice if wanted): the
      bridge's consoles on a page of their own (17: most of its 4.5 MB
      back, a call more on every look down the corridor); one index a
      hair style, the ranks and the beard as draw ranges of it (18:
      ~1.4 MB); the rooms' atlases in one texture array (19: ~4 calls on
      concourse 0, at a hook in every map chunk and the atlases all one
      size - a desk's Ten Forward is 2048); a material drawn by deck 8's
      merge and the wings' batch both - the walls, the rail, the wood,
      the ceiling, the pages - as one (19: ~9 calls on concourse 0 and
      wing lab 3; deck 8's merges in the batch, its forward cull, room
      hiding and shadows per instance). Nothing of the captain's to tick:
      no look changed.
    The report:
    <https://<server>/media/reports/2026/11/deck-remodel-slice-19-the-models-materials-and-t-2d56a692.html>.
20. **Deck 8's merges in the wings' batches** (Number One's night
    program of 20 to 23, from the captain's order of 2026-12-10; no look
    changed, no credits). **Built** (2026-12-10):
    - **What escaped** (a boot probe of main, and one frame's draws of
      concourse 0 and wing lab 3, the crew held): ten materials were drawn
      by deck 8's merge (mergeStatic) and by the wings' batch (batchDeck,
      slice 15) both - the walls (M.wallLow, M.wallCorr), the rail, the
      ceiling, the wood, the brushed family, the glows, the readings'
      page, a sign's canvas and the door leaves (deck 8's own and the
      wings', two batches) - and the glows twice in deck 8 alone (slice
      19's deck-wide merge and the one aft of the bridge, one material).
      None is a room's (roomTag, roomOf); the glows' second merge and the
      sign lie aft of the bridge (aftBox); the two families have dressing
      ranges. The dump's ~9 calls on concourse 0 were mostly not calls:
      looking forward, the wings' instances are frustum-culled, and a
      batch with none to draw issues nothing (three counted 92 and 91 on
      that frame where the dump saw 95 and 86); in wing lab 3, 9 real.
    - **The cut** (`batchDeck`'s `join`, `WingPart`, `wingShow`,
      `castOnly`): deck 8's merges are offered to the wings' batches at
      boot; one of a material a batch draws, with its attributes and
      receiveShadow, is an instance of it in the world's frame. The batch
      is then the scene's, no longer a part of the wings' cells (hidden
      whole forward of the concourse), and each instance of it is a
      WingPart, holding what held the merge: its visibility (aftHide's,
      hideStandin's) and, a wing's, the wings' (`wingShow`, from the
      frame's forward cull), its dressing range (dressRange sets the
      batch's record of that geometry: three keeps no draw range of a
      geometry's own), its stand-ins' and props' ranges (moved by their
      start in the batch, as a cell merge's are), aftHide's test (by
      aftBox, as aftObjects took the merge). The shadow maps are drawn
      from the instances whose mesh cast (`castOnly` hides the others for
      the depth pass's lists, then puts them back): deck 8's cast, the
      wings' cells never did. Every door of deck 8 is in one batch, the
      wings' leaves hidden with the wings. Room hiding: no merge roomHide
      could take is joined (none today), so it is as it was. Not under
      ?lightmap.
    - **The first build's fault**: in the wing lab +40.5 k triangles -
      M.trim's and M.console's wings' merges are nothing but stand-ins,
      all collapsed once the models land, and main hid that batch whole;
      joined with deck 8's merge it never was all collapsed. Each instance
      of a joined batch is now hidden alone once its own vertices all are.
      The second build's: +3.7 MB at the walk's end (253.2): deck 8's
      M.trim and M.console merges are nothing but stand-ins, hidden whole
      once the models land, and main never sent one not seen by then; in a
      batch they went with the rest. A merge that is all stand-ins is no
      longer offered.
    - **Numbers** (deckshots low, 390x844 at 3x, the crew held, the drum
      shut and its walkers away, the night watch held at day, main
      0.445.0 beside the branch; slice 19's looks):

      | | main | branch |
      |---|---|---|
      | the 56 looks' calls | 3462 | 3373 |
      | looks over 120 | 0 | 0 |
      | the worst | 95 (wing lab 3) | 84 (wing lab 3) |
      | concourse 0 / wing lab 3 | 81 / 95 | 80 / 84 |
      | concourse 1 / 3 | 60 / 59 | 53 / 52 |
      | sickbay 1 / 2 / 3 | 69 / 69 / 80 | 59 / 61 / 69 |
      | the bridge 0 / 1 / 2 / 3 | 43 / 43 / 53 / 43 | 43 / 43 / 53 / 43 |
      | bridge door open / doorway / out aft / out fwd | 77 / 75 / 73 / 59 | 76 / 73 / 72 / 58 |

      37 looks fell (by 1 to 11), 18 held, deck 7's cabin 1 rose by a
      call and 72 triangles. The looks that see the wings fell most
      (deck 8's sickbay, the concourse's port and starboard, the wing
      lab); elsewhere on deck 8 by one, the glows' two merges one call
      (the bridge's looks held: its aft one is hidden there, aftHide on
      the instance, as on its merge). Triangles equal in 48 looks; in 8
      a draw of 72 triangles (and a call) comes or goes, both ways and on
      decks 7 and 12 too, which the cut does not touch: the frame's draw
      slices 18 and 19 saw. Two runs of the branch differ by a call in
      four looks, triangles equal (the same drift). Pixels: every
      difference looked at, and none on a surface the cut touches - the
      black hole's disc and beam (the concourse, the bridge's viewscreen,
      the wing lab's and Ten Forward's windows), the holograms (the wing
      lab, stellar sciences, the corridor's end), the arboretum's plants,
      the planet, the asteroids and the stars past the windows, the cat
      on the ready room's sofa, a walker's head (the hold's drift), the
      header's saved pill. High (pictures only: its counters see the
      composer's last pass): the grain at the over-4 level in every look
      (0.3-3%), over 24 the same causes and a console's blinking lights;
      none on the walls, the rail, the wood, the ceiling, the pages, the
      doors or the families.
    - **Memory** (deckmem `--check`, low, 3 loops): passes; the walk's
      end 249.4 MB GPU (main 249.5), the peak 371.3 (371.4), textures
      equal (154.2); boot 213.3 (200.4): the buffers 76.6 to 89.4, the
      wings' share of the joined materials sent with deck 8's from the
      first frame, where main sent it when the wings were first seen
      (one buffer a batch: the price of the join). Programs 76 to 79 at
      the walk's end (the batched depth passes of the shadow maps). Room
      entry median 5448 ms (5025).
    - **The architect**: every object of every deck 8 room lifted by a
      patch (`deck.obj(name).move`), main and the branch: the same 1131
      (the same names), no error; pictures before and after at the
      concourse's port and starboard and down the corridor: the lifted
      props in place on both (the differences the walkers, a door they
      open and the beam). A prop's ranges in a joined batch are moved by
      their start, as a cell merge's are, so propLift zeroes and puts back
      its own vertices.
    - **Left**: a generated room's own cell merges draw the same
      materials a third time - wing lab 3's rail, wood, ceiling, page and
      two families beside the joined batches, and three of its room's
      merges beside deck 8's (~9 calls of its 84), built when the lab is
      near. Into the joined batch as instances would be the next cut (its
      buffers sized at boot: a room's share reserved, or the batch
      grown). Nothing of the captain's to tick: no look changed.
    The report:
    <https://<server>/media/reports/2026/12/deck-remodel-slice-20-deck-8-s-merges-in-the-win-1634ef55.html>.

21. **The bridge's consoles on a page of their own** (Number One's night
    program of 20 to 23; no look changed, no credits). **Built**
    (2026-12-11):
    - **What escaped** (a boot probe of main recording packScreens'
      groups, low and high alike): deck 8's one page, 2048 x 2464 (5.05
      M texels, 21 canvases), held the bridge's ten consoles - four 1024
      x 512, six 1024 x 256, 3.67 M texels - beside the corridor's,
      the concourse's, the wings' and the lifts' screens and the door
      plates' atlas (one canvas whose plates span every room, the
      bridge's too: it stays). The bridge is no room of roomHide's (a
      circle, no rect), so its consoles were keyed with the corridor's.
    - **The cut** (`roomsOf`'s "bridge", `bridgePages`, `bridgeMerges`,
      `bridgePageHide`, `drumShut`): a canvas whose meshes all lie on
      the main bridge is grouped apart, so the bridge's consoles are a
      page of their own, 2048 x 1792 with no slack, and the corridor's
      2048 x 928 (1.90 M). The page's merge is hidden for the main render
      while the drum's doors are all shut and the eye is off the bridge
      (its doorway forward of the door is the bridge's), as roomHide
      takes a room's - also on a frame that redraws the shadow maps,
      which roomHide is not: it casts none (MeshBasic). The page is sent
      (`renderer.initTexture`, as roomWarm does) when the eye comes
      within 8 m of the bridge's door, before the door parts, not in the
      frame it does (a 3.7 M-texel upload); and let go when the deck is
      left (`switchDeck`, its canvas kept: a redraw still lands on its
      tile, and the next frame that draws the bridge sends it whole), as
      releaseAtlases lets go a room type's atlas. The order's price, a
      call more down the corridor, is not paid there: behind the shut
      door the page is not drawn at all; it is paid on the bridge's own
      looks, where the consoles are now a call apart from the plates.
    - **The first build's fault**: the hide stood down on a shadow frame
      as roomHide does, and the boot's first frame redraws the shadow
      maps: the page was sent there. Hidden on those frames now; the boot
      is still +2.6 MB, for a cause of its own (Memory).
    - **Numbers** (deckshots low, 390x844 at 3x, the crew held, the drum
      shut and its walkers away, the night watch held at day, main
      0.445.1 beside the branch; slice 19's looks):

      | | main | branch |
      |---|---|---|
      | the 56 looks' calls | 3373 | 3378 |
      | looks over 120 | 0 | 0 |
      | the worst | 84 (wing lab 3) | 84 (wing lab 3) |
      | concourse 0 / wing lab 3 | 80 / 84 | 80 / 84 |
      | corridor 0 / 1 / 2 / 3 | 69 / 61 / 70 / 55 | 69 / 61 / 71 / 55 |
      | the bridge 0 / 1 / 2 / 3 | 43 / 43 / 53 / 43 | 44 / 44 / 55 / 44 |
      | bridge door open / doorway / out aft / out fwd | 76 / 73 / 72 / 58 | 78 / 74 / 72 / 59 |

      The bridge's four looks and its doorway views a call more each (the
      consoles' page; out fwd and the doorway see in through the open
      door); the corridor's looks held, 20 triangles fewer (the
      consoles' ten quads, drawn with the corridor's page until now in
      every look off the bridge: 20 looks of deck 8 -20). Every other
      change is the frame's draw of 72 triangles and a call that slices
      18-20 saw come and go, on decks 7 and 12 too (-92 and +52 are it
      with the 20). Pixels: every difference looked at, none on a
      console's screen - the black hole's disc and the asteroid by it
      (the bridge's viewscreen, the concourse), the hologram (the
      corridor's end, the wing lab, stellar sciences), the arboretum's
      water and leaves, the planet, the comet and the asteroids past the
      windows, a walker's head, a console's blinking front lights, the
      header's saved pill (and its wrap on deck 7's quarters). High
      (pictures only): the grain at the over-4 level in every look
      (0.8-4%), over 24 the same causes.
    - **Memory** (deckmem `--check`, low, 3 loops): passes; the walk's
      end 233.4 MB GPU (slice 20: 249.4), the peak 355.3 (371.3),
      textures at the walk's end 138.2 (154.2): the walk never comes near
      the bridge, so its page never goes up, and the corridor's is 3.15 M
      texels smaller - slice 17's 4.5 MB back and more (the whole page,
      the consoles with it, was on the GPU from the first frame). The boot 215.9
      (213.3): at deckmem's boot a walker is in the bridge's door (0.3,
      -29.3; the door 0.96 open) and the eye at (0, 2) looks down the
      corridor through it, so the bridge is drawn and both pages are up
      - 2.6 MB over the one page's. Room entry median 4952 ms (5448).
    - **The architect**: every object of every deck 8 room lifted by a
      patch, main and the branch: the same 1131, no error. No prop of
      the architect's draws the page (the consoles' screens are
      code-built).
    - **Left**: the bridge's other materials are still drawn down the
      corridor behind its shut door - the drum, its chairs, its rail -
      and the same rule could take the whole bridge as roomHide takes a
      room (its calls on corridor looks, measured first). A generated
      room's own cell merges (20). Nothing of the captain's to tick.
    The report:
    <https://<server>/media/reports/2026/12/deck-remodel-slice-21-the-bridge-s-consoles-on-a-781aa35b.html>.

22. **The rooms' atlases in one texture array** (Number One's night
    program of 20 to 23, its last: the captain ended it at 22; no look
    changed, no credits). **Built** (2026-12-11):
    - **The measurement** (one frame's draws, deckshots' hold, main
      0.445.2): concourse 0 on low drew 7 room atlases of its 95 calls -
      the corridor's, the bridge's, the arboretum's, the lounge's, the
      lab's, the sickbay's and the concourse's own merges, each in three
      maps of its own and alike in all else; wing lab 3 9 (6 of deck 8's,
      3 of its cell's); high adds the dressing meshes (10 and 14). Every
      one was a KTX2 of 1024², transcoded to one format (BC7 in
      headless Chromium, ASTC or ETC2 on a phone): nothing to pad on a
      phone, and on a desk only Ten Forward's 2048 webp apart. The
      memory: the same texels - the boot's nine room types are held for
      the session anyway (atlasHeld) - so the array costs nothing if the
      2D maps are never sent, which is the build's one condition.
    - **The cut** (`atlasArray`, `atlasHook`, `atlasBatch`,
      `atlasGate`): once the boot's room types have landed, and before
      any is drawn, those whose three maps are compressed, of one size,
      format, mip count and colour space (the largest such group, the
      hull's apart: its greebles read its maps) are laid end to end per
      mip level into three CompressedArrayTextures, a layer a room
      (`atlas:deck8_base` etc.); the 2D maps are dropped unsent, their
      bytes with them. Each room's material keeps its object (a cell's
      merge, a lifted placement and a patch's model use it) and samples
      its layer by a uniform; `atlasHook` resolves the ten map chunks
      and makes every `texture2D` of map, normalMap, aoMap, roughnessMap
      and metalnessMap a `texture` of a sampler2DArray at that layer.
      Then each room's main merge (placeModels' hero and furniture mesh)
      is an instance of one BatchedMesh in a clone of the material whose
      layer is the instance's slot (`ATLAS_BATCH`, a uniform array of
      16); what held the merge holds a WingPart (slice 20's): aftHide,
      roomHide (roomTag, for a merge wholly in one room's rect, as
      roomObjects took it: Ten Forward's, the ready room's, the lounge's,
      the arboretum's, the lab's), a patch's lift (`p.lift`, its vertices
      where the batch put them), culled one by one. A boot cell's
      placement waits for the array (`atlasGate`). The dressing meshes
      stay apart (tickDressing's, each with its contact patches), as do
      the webps' RGBA8 and everything under ?lightmap.
    - **The first build's fault**: a generated deck's batchDeck puts a
      cell's merge of a room's material in a BatchedMesh of its own, and
      the hook read the batch's slots there too - empty, layer 0: deck
      12's sickbay door frames came out in the bridge's texels (deck 12
      corridor 0, 9% of the picture over 24). The slots are read under
      ATLAS_BATCH alone now, a define of the one batch's material.
    - **Numbers** (deckshots low, 390x844 at 3x, the crew held, the drum
      shut and its walkers away, the night watch held at day, main
      0.445.2 beside the branch):

      | | main | branch |
      |---|---|---|
      | the 56 looks' calls | 3378 | 3299 |
      | looks over 120 | 0 | 0 |
      | the worst | 84 (wing lab 3) | 81 (wing lab 3) |
      | concourse 0 / wing lab 3 | 80 / 84 | 76 / 81 |
      | corridor 0 / 1 / 2 / 3 | 69 / 61 / 71 / 55 | 67 / 61 / 67 / 54 |
      | the bridge 0 / 1 / 2 / 3 | 44 / 44 / 55 / 44 | 44 / 45 / 51 / 44 |
      | bridge door open / doorway / out aft / out fwd | 78 / 74 / 72 / 59 | 73 / 71 / 69 / 58 |

      79 calls fewer over deck 8's looks, the most where most rooms are
      seen (the sickbay 0 and corridor 2 -4, the bridge's doorway views
      -1 to -5); the generated decks' looks held (their rooms' merges are
      their cells'). Triangles equal in every look but the frame's draw
      of 72 that slices 18-21 saw come and go (+72 in 8, -72 in 6, -144
      in 2). Pixels: every difference looked at, none on a model's
      surface - the black hole's disc (the bridge's viewscreen, Ten
      Forward's and the labs' windows), the hologram (the corridor's
      end, stellar sciences, the concourse's), the arboretum's water and
      leaves, the comet, a walker's head, the header's saved pill (and
      its wrap on deck 7's quarters).
      High (pictures only: its counters see the composer's last pass):
      the grain at the over-4 level in every look, over 24 the same
      causes and the asteroids past the ready room's skylight, the
      planet's clouds and the light strip's bloom in Ten Forward.
    - **Memory** (deckmem `--check`, low, 3 loops): passes; the
      walk's end 235.1 MB GPU (slice 21: 233.4), the peak 357.0 (355.3),
      textures at the walk's end equal (138.2): the arrays hold the
      texels the 2D maps held, and those are never sent. The +1.7 MB is
      buffers (94.4 to 96.1): the batch's own (one index and vertex
      buffer for the nine merges, its matrices and indirection), not
      measured apart.
      Under Number One's line (4 MB at the walk's end for 4 calls). The
      boot is 234.8 (215.9), textures 125.8 to 141.8: an array goes up
      whole, so every one of the nine room types is sent with the first
      frame that draws any, where a room's maps went up when it was
      first seen or warmed (roomWarm) - deck 8's own, held for the
      session, are all up by the walk's first lap either way. The JS
      heap at the loops' ends 450-459 MB, slice 21's 458 / 275 / 284:
      deckmem's ~150 MB from run to run (slices 18-20's 441-502). Room
      entry median 4959 ms (4952).
    - **The architect**: every object of every deck 8 room lifted by a
      patch, main and the branch: the same 1131, no error; pictures after
      at the concourse's port and starboard and down the corridor: the
      lifted props in place on both (a lift's vertices zeroed in the
      batch's buffer at the merge's start, as slice 20's in a joined
      batch). A lifted placement and a patch's model are meshes of their
      room's material: its layer by the uniform.
    - **The night's tally** (20, 21 and 22; the captain ended the
      program at 22, slice 23 cancelled; deckshots low, 390x844 at 3x,
      the crew held, each slice's own pair: 20 3462 to 3373, 21 3373 to
      3378, 22 3378 to 3299 - 163 calls by the steps, 162 from slice 19 3461):

      | | slice 19 | slice 22 |
      |---|---|---|
      | the 56 looks' calls | 3461 | 3299 |
      | looks over 120 | 0 | 0 |
      | the worst | 95 (wing lab 3) | 81 (wing lab 3) |
      | concourse 0 / wing lab 3 | 81 / 95 | 76 / 81 |
      | bridge door open / doorway / out aft / out fwd | 79 / 74 / 73 / 59 | 73 / 71 / 69 / 58 |
      | the walk's end / the peak (deckmem, low) | 249.5 / 371.4 MB | 235.1 / 357.0 MB |
      | boot (deckmem, low) | 200.4 MB | 234.8 MB |

      The walk's end and the peak 14.4 MB under slice 19's (21's page
      -16.0, 22's batch +1.7, 20 0); the boot 34.4 over (20's wings'
      share sent with deck 8's +12.9, 21's walker in the bridge's door
      +2.6, 22's array whole +18.9). Every look's pictures as slice 19's
      but for the causes each slice named; triangles equal but the
      frame's 72-triangle draw that comes and goes.
    - **Left open across the night** (each a slice if wanted): one
      index a hair style, the ranks and the beard as draw ranges of it
      (18: ~1.4 MB; the night's 23, cancelled by the captain); the
      whole bridge behind its shut door as a room is (21: its calls on
      the corridor's looks, measured first); a generated room's own
      cell merges into the joined batches and the atlas batch (20 and
      22: wing lab 3's ~9 and its 3 atlas calls, the buffers sized at
      boot or grown); deck 8's dressing meshes as instances of the atlas
      batch (22: high's 3 on concourse 0, with tickDressing's visibility
      and their contact patches); the generated rooms' types in an
      array of their own per deck (22: made again on a ride, as their
      atlases come and go with the deck). Open since slice 2: whether
      the iPhone's Safari has `WEBGL_multi_draw` - every batch's calls
      are one only with it, the captain's phone answers with
      `deck.html?stats`. Nothing of the captain's to tick: no look
      changed.
    The report:
    <https://<server>/media/reports/2026/12/deck-remodel-slice-22-the-rooms-atlases-in-one-t-bd31a89d.html>.

**The credits, all ten:** 1.5-3 (4) + 0-24 (5) + 0-12 (7) + 0-12 (10):
**about 2-50 Higgsfield credits**, most of it only if a scripted sofa,
bed, chair or plant reads as a block. Tripo API credits: 10 if the
image-to-multiview trial (section 2) is wanted, 40 a prop on that road,
on a paid account only.

**Recommended first:** 1 and 2 (the iPhone's memory and its frame,
0 credits), then 3 (one evening, decides every look after it), then 4
and 5.

## 7. Not verified

- **Higgsfield's 3D jobs are in no public doc**: names, parameters and
  prices are the CLI's own (`model get`, `generate cost`, 1.2.2). What
  `3d_jutsu_angles` (2.5 credits) makes was not tried; whether
  Higgsfield's H3.1 job uses Tripo's `delight` or `smart_low_poly`
  internally is not said anywhere (its parameters do not include them).
- **Higgsfield's credit in money**: the billing page's example (1.5
  credits = $0.094) is marked illustrative, so Tripo's API (1 credit = 1
  cent) and Higgsfield's are not compared in money here.
- **Tripo's P-series prices**: the price list's P tab did not render as
  text; 8e was billed 50 for a P1 multiview. Tripo's output sizes for
  `texture_quality` standard and detailed are not in the docs (2048²
  and 4096² are what 8b and 8e got). Tripo's v3 generation docs have no
  `style` parameter (asked for in the order; none found).
- **Tripo's own input tips** come from its tutorials as search quoted
  them (the pages answer 403 to a fetch).
- **iOS Safari's WebGL memory limit** is from forum reports, not Apple.
- **The call budget** (~100-120 on a phone) is two blogs' working rule,
  not a spec; our own number comes from deckshots and the captain's
  phone.
- **KTX2 sizes** on our atlases were measured by slice 1 (section 6, its
  "Built"); what an iPhone's Safari transcodes to (ASTC or ETC2) is
  WebKit's in Playwright, not a real phone's.

## 8. The report

<https://<server>/media/reports/2026/10/deck-remodel-practice-pipeline-slices-89097d56.html>: this doc, with six of the survey's sheets (engineering, quarters,
the conference room, hydroponics, sickbay, the gym) before section 6.
