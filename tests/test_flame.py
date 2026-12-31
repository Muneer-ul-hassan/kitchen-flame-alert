import os, sys
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
import numpy as np
from flame import measure, status_for, AlertCounter

def frame_with_flame():
    f = np.zeros((540, 960, 3), np.uint8)
    f[250:400, 400:600] = (0, 140, 255)  # bright orange block in stove zone
    return f

def test_flame_detected():
    pct, box = measure(frame_with_flame())
    assert pct > 5 and box is not None

def test_dark_frame_no_flame():
    pct, box = measure(np.zeros((540, 960, 3), np.uint8))
    assert pct == 0 and box is None

def test_status_and_alerts():
    assert status_for(1) == 'NORMAL'
    assert status_for(5) == 'WARNING'
    assert status_for(20) == 'ALERT'
    c = AlertCounter()
    for t, p in [(0, 1), (1, 20), (2, 25), (3, 1), (4, 30)]:
        c.update(t, p)
    assert c.alerts == 2 and c.events == [1, 4]
