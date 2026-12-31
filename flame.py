"""Kitchen flame measurement: HSV flame pixels inside a calibrated stove zone.

Demo proxy, not a certified fire detector: orange/yellow high-saturation
bright pixels in the stove ROI. Production version is trained/calibrated
on the buyer's own kitchen camera.
"""
import cv2
import numpy as np

# Stove zone in a 960x540 working frame (x1, y1, x2, y2), calibrated on the
# demo footage so wall glow outside the cooking area is excluded.
ROI = (280, 120, 760, 470)
WARN_PCT = 4.0
ALERT_PCT = 8.0
RESET_PCT = 3.0


def flame_mask(frame960):
    x1, y1, x2, y2 = ROI
    roi = frame960[y1:y2, x1:x2]
    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    return cv2.inRange(hsv, np.array([5, 150, 200]), np.array([38, 255, 255]))


def measure(frame960):
    """Return (flame_pct_of_zone, box_in_960_coords or None)."""
    mask = flame_mask(frame960)
    pct = 100.0 * float(mask.mean()) / 255.0
    # Stricter core mask for the drawn box so orange wall-glow does not
    # stretch the box across the whole zone.
    x1, y1, x2, y2 = ROI
    hsv = cv2.cvtColor(frame960[y1:y2, x1:x2], cv2.COLOR_BGR2HSV)
    core = cv2.inRange(hsv, np.array([5, 190, 235]), np.array([38, 255, 255]))
    cnts, _ = cv2.findContours(core, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    box = None
    if cnts:
        c = max(cnts, key=cv2.contourArea)
        if cv2.contourArea(c) > 150:
            bx, by, bw, bh = cv2.boundingRect(c)
            box = (x1 + bx, y1 + by, x1 + bx + bw, y1 + by + bh)
    return pct, box


def status_for(pct):
    if pct >= ALERT_PCT:
        return "ALERT"
    if pct >= WARN_PCT:
        return "WARNING"
    return "NORMAL"


class AlertCounter:
    """Counts flare-up events: crossing ALERT after dropping below RESET."""

    def __init__(self):
        self.alerts = 0
        self.armed = True
        self.events = []

    def update(self, t, pct):
        if self.armed and pct >= ALERT_PCT:
            self.alerts += 1
            self.events.append(round(t, 2))
            self.armed = False
        elif pct < RESET_PCT:
            self.armed = True
        return self.alerts
