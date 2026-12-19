# 3D models and credits

The Custom Shop renders real glTF models with PBR materials, HDRI lighting and contact
shadows (three.js via react-three-fiber). All models below are published on Sketchfab under
**CC Attribution 4.0**, so they can be used with credit to the author

| Slot in the configurator | Model | Author | Link |
|---|---|---|---|
| Turntable, belt drive | Yamaha TT-300 Record Player | AleixoAlonso | https://sketchfab.com/models/3577a2a1a0c24218bd5d768beccf218e |
| Turntable, direct drive | MK2 1210 Turntable - Old | GRIP420 | https://sketchfab.com/models/201817db6b0d45c29ead1b3b65b33b94 |
| Electric, offset (S-style) | Fender Stratocaster Guitar | Ryan_Nein | https://sketchfab.com/models/15a37147641b4c1b963bb494b234593f |
| Electric, single-cut (LP-style) | Gibson Les Paul Standard Guitar | petshopboy6900 | https://sketchfab.com/models/564fe72ec70e471282890b10b819076e |
| Electric, double-cut (SG-style) | Gibson SG Guitar | Ryan_Nein | https://sketchfab.com/models/2007af7561fe46958d1f7e92dff8a40d |
| Acoustic, dreadnought | Western Acoustic Guitar | Tomas_Tew | https://sketchfab.com/models/044df4afd5bf442d8b0d71d80837557b |
| Acoustic, concert | DD Acoustic Guitar | Igor Bistritski (discodancer) | https://sketchfab.com/models/4eeb8f55c0de4521af948a343094baa4 |
| Hero shot (home page) | Pioneer PLX-1000 Turntable Ltd. (Remastered) | Mateusz Kołakowski (geppettoo) | https://sketchfab.com/models/147cd49228e24746a6a2b3c45440d989 |

Changes to the originals, as CC BY asks to note them: every model is optimized (see below),
and on the belt drive the RCA and Yamaha marks are painted out of the base colour texture.
Rebuilding that slot with `npm run models` brings them back, so paint them out again after it.
Products in the shop carry Deadwax names

The product photos in `frontend/public/products/` are studio renders of these same models,
made with the builder scene, so they are covered by the same credits

## How to download (needs a free Sketchfab account)

1. Sketchfab creates new accounts only through Epic Games: press **Epic Games** on the login
   page and continue with Google or Apple, no games or launcher needed
2. Open each link from the table, press **Download 3D Model**, pick **glTF**
3. Put the zips into `frontend/public/models/_raw/` as they are, then unpack each one into
   `_raw/x/<zip name>/`
4. `_raw/` is git-ignored, only optimized models are committed

## What happens next

`npm run models` in `frontend/` runs [gltf-transform](https://gltf-transform.dev) on every
slot from `scripts/optimize-models.mjs`: dedupe, weld, light simplify, meshopt compression and
textures to 2K WebP. All eight sources were 140 MB, the optimized `.glb` files are 11 MB together.
`npm run models electric-offset` rebuilds one slot. The viewer stands every guitar up on its own:
the longest side goes vertical and the wider end (the body) goes down

## Album covers

Covers are not stored in the repo. The seed script resolves each album in MusicBrainz and the
site loads the image from [Cover Art Archive](https://coverartarchive.org). Covers are © their
respective owners and are used here only for a non-commercial student demo
