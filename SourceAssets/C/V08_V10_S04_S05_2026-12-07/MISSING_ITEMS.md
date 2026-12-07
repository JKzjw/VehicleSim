# Missing Items and Exclusions

## Delivered

- V08 CompactCar original GLB and embedded original texture.
- V09 OffroadSUV original GLB and embedded original texture.
- V10 Van original GLB and embedded original texture.
- S04 official modular City Kit (Roads) 2.2 source archive.
- S05 official modular Nature Kit 2.1 source archive.

## Not Included

- S04 and S05 are not assembled Blender/Unreal scene projects. Only the official
  modular model kits are supplied, as required for source-only handoff.
- V08-V10 do not include UE Blueprint, Physics Profile, LOD, collision proxy,
  Unreal material, or final screenshots. These are explicitly deferred to B.
- Nature Kit 2.1 has no material texture image dependency. Its models are
  vertex-colored; the PNG files in the archive are isometric previews.

## Candidate or Blocked Sources

- GrabCAD VW Beetle and VW Transporter T6 pages returned CloudFront HTTP 403
  during licensing and download verification. Their redistribution terms were
  not confirmed, so no binary was added.
- CGTrader Mercedes 560 SEL, old rusty car, and police car pages returned
  CloudFront HTTP 403 during licensing verification. No binary was added.
- A local `Mercedes+Benz+560+SEL.blend.zip` archive exists, but it contains no
  license or attribution file. V11 remains a candidate only and is not included
  in this source commit or any formal scene.
