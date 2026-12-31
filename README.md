# Kitchen Flame Alert

One existing kitchen camera measures flame size in the stove zone every
second and alerts the manager when a flare-up crosses the limit — before
a pan fire spreads. Built for restaurants, cloud kitchens and hotel
kitchens (UK first).

## How it works
- Calibrated stove zone on the camera view (`src/flame.py`, ROI).
- HSV flame-pixel measurement inside the zone, median-smoothed.
- Status NORMAL → WARNING (≥4% of zone) → ALERT (≥8%); flare-up events
  counted when the flame crosses the alert line after settling.
- Demo result: peak 36% of stove zone, 2 flare-ups caught (3.8s, 7.9s).

## Run
```
python3 demo/reel_builder.py
```
Outputs the 1080x1920 reel, cover, frame-check tile and metrics.

## Honest limits
- Demo proxy (colour-based flame pixels), not a certified fire detector
  and not a replacement for smoke/heat alarms or suppression systems.
- Orange glow can inflate the percentage; thresholds and the stove zone
  are calibrated per camera. Production version is trained/calibrated on
  the buyer's own kitchen footage.
- Footage: Pexels free licence https://www.pexels.com/video/34720127/
  (segment 1.2–12.7s, once, natural speed, no loop).
