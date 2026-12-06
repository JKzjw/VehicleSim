# C V05 Integration Fix - 2026-12-06

## Integration

- A integration baseline: `a5501f7`
- A V05 merge commit: `257eff8`
- Final C branch: `codex/g1-c-v05-v04-final`
- Engine: Unreal Engine 5.8.4
- Default Unity Build: PASS

The final C branch merges the completed C branch `a29833e` onto A's
`feat/g1-c-v05-integration` baseline.

## Conflict Resolution

- V05 Blueprint, PhysicsProfile, vehicle Profile, collision proxy, and V05 UI
  remain from C's V05 integration.
- A's unique vehicle/scene registry policy is preserved.
- Registry was normalized to exactly:
  - `DA_VehicleProfile_V04`
  - `DA_VehicleProfile_V05`
  - `DA_VehicleProfile_V06`
  - `DA_SceneProfile_S03`
- Duplicate V06 and null entries were removed.
- A's independent podium respawn path is retained.
- C's V04/V06 physics, reset, staged acceptance, and UI-camera fixes are
  retained.

## Root Causes Closed

- Spring mass setup now uses COM-relative positions during sprung-mass
  calculation, then restores body-local positions for physical wheel contact.
- V04 S03 free-drive speed is sampled at its peak before the end wall.
- V04 reset restores X/Y/yaw while preserving physical landing Z and verifies
  four wheel contacts at the simple-floor plane.
- Reset remains neutral until throttle, avoiding idle creep.
- The V04 A spawn marker is inside the simple-floor bounds.
- Environment acceptance accepts the simple-floor actor as a valid ground
  owner while retaining explicit wall/podium collision ownership.
- Podium launch waits for delayed reset synchronization before applying the
  scripted impact velocity.
- Environment local-X limits are derived from vehicle forward extent.
- Head-on event count records one first event per vehicle.
- Parameter UI frames the active vehicle and resets to the saved initial pose.

## Final Results

V04:

- Spawn inside bounds: PASS
- Free drive: PASS, peak `11.171 km/h`
- Steering: PASS
- Brake: PASS
- Reset: PASS
- Four grounded reset wheels: PASS
- Environment wall/podium: PASS
- Head-on: PASS, 2 events
- Parameter behavior: PASS
- Parameter UI/telemetry: PASS

V05:

- Spawn inside bounds: PASS
- Free drive: PASS, peak `13.188 km/h`
- Steering/brake/reset: PASS
- Environment wall/podium: PASS
- Head-on: PASS, 2 events
- Parameter behavior: PASS
- Parameter UI/telemetry: PASS

The final V04/V05 logs no longer contain:

```text
Spring configuration is invalid
```

## LFS Verification

The branch was pushed with all referenced LFS objects. A separate clean LFS
storage successfully fetched the four V05 key objects directly from GitHub:

- V05 Blueprint: `f2679e9...`
- V05 collision proxy: `0124f12...`
- V05 physics profile: `8e53558...`
- V05 vehicle profile: `fd25a78...`

The sizes match the local verified assets. See:

- `Docs/Reports/C/V05IntegrationFix_2026-12-06/LFS_Verification.json`

## Evidence

- `Docs/Reports/C/V05IntegrationFix_2026-12-06/`
- `Docs/Images/C/V05IntegrationFix_2026-12-06/`
- `Docs/Logs/C/V05IntegrationFix_2026-12-06/`

V05 UI screenshots in this report are UI/telemetry evidence. Final V05 visual,
material, lighting, LOD, and performance signoff remains B's scope.
