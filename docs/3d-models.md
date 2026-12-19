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
| Acoustic, concert | DD Acoustic Guitar | piscopancer | https://sketchfab.com/models/4eeb8f55c0de4521af948a343094baa4 |
| Hero shot (home page) | Pioneer PLX-1000 Turntable Ltd. | mateuszkolakowski | https://sketchfab.com/models/147cd49228e24746a6a2b3c45440d989 |

Brand logos baked into textures are removed during optimization, products in the shop
carry Deadwax names

## How to download (needs a free Sketchfab account)

1. Sign up at sketchfab.com (email or GitHub login is enough)
2. Open each link from the table, press **Download 3D Model**
3. Pick **glTF** (the original one, not "auto converted USDZ"), a zip is downloaded
4. Put the zips into `frontend/public/models/_raw/` named by slot, for example
   `turntable-belt.zip`, `electric-offset.zip`, `acoustic-dreadnought.zip`
5. `_raw/` is git-ignored, only optimized models are committed

## What happens next

`npm run models` in `frontend/` unpacks the zips and runs
[gltf-transform](https://gltf-transform.dev): meshopt compression, textures to 2K WebP,
dedupe and prune. A 40 MB source usually ends at 2-5 MB. Parts that the configurator
switches (pickups, bridge, platter, tonearm) get stable node names so the app can
show, hide or re-material them by option code from the API

## Album covers

Covers are not stored in the repo. The seed script resolves each album in MusicBrainz and the
site loads the image from [Cover Art Archive](https://coverartarchive.org). Covers are © their
respective owners and are used here only for a non-commercial student demo
