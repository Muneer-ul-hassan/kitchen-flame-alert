"""Kitchen Flame Alert reel (31 Dec 2026, empty-shelf reject ke baad subject change).
Source: Pexels 34720127 restaurant kitchen, 1920x1080, segment 1.2-12.7s once
natural speed, no loop. Frames pehle dekhe: chef, chhoti aag, 5s par bara
flare, sakoon, 9-11s doosra bara flare. Reject: 32046423 close-up blown-out,
33738989 close-up kitchen context nahi.
Measurement: HSV flame pixels stove zone mein (src/flame.py), status
NORMAL/WARNING/ALERT, flare events count. Layout horizontal full width
zoom out, title upar, counter neeche x80-820, safe zone x60-900/y240-1500."""
import asyncio, json, os, subprocess, sys
sys.path.insert(0, os.path.expanduser('~/.local/lib/python3.12/site-packages'))
ROOT = os.path.expanduser('~/workspace/cv-projects/kitchen-flame-alert')
sys.path.insert(0, f'{ROOT}/src')
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
from flame import measure, status_for, AlertCounter, ROI

SRC = f'{ROOT}/assets/source_kitchen_flame.mp4'
OUT = f'{ROOT}/output'
BED = os.path.expanduser('~/workspace/cv-projects/checkout-queue-alert/output/_bed_user.wav')
W, H, FPS = 1080, 1920, 30
START, DUR = 1.2, 11.5
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
FW, FH, FY = 1080, 608, 545
SC = FW / 1920.0
GREEN, RED, AMBER = (60, 220, 110), (255, 60, 60), (255, 190, 40)
def font(s): return ImageFont.truetype(FONT, s)
def text(d, xy, s, size, fill=(255, 255, 255), anchor='la'):
    d.text(xy, s, font=font(size), fill=fill, anchor=anchor, stroke_width=3, stroke_fill=(0, 0, 0))

cap = cv2.VideoCapture(SRC); sfps = cap.get(cv2.CAP_PROP_FPS)
cap.set(cv2.CAP_PROP_POS_FRAMES, int(START * sfps))
frames = []
while len(frames) < int(DUR * sfps):
    ok, f = cap.read()
    if not ok: break
    frames.append(f)
cap.release(); print('fps', sfps, 'frames', len(frames), flush=True)

# measure every 2nd frame, median-smooth over ~0.5s
raw = {}
for i in range(0, len(frames), 2):
    small = cv2.resize(frames[i], (960, 540))
    raw[i] = measure(small)
keys = sorted(raw)
smooth, counter, alerts_at, peak = {}, AlertCounter(), {}, 0.0
for j, k in enumerate(keys):
    window = [raw[keys[m]][0] for m in range(max(0, j - 3), min(len(keys), j + 4))]
    pct = float(np.median(window)); smooth[k] = pct
    peak = max(peak, pct)
    alerts_at[k] = counter.update(k / sfps, pct)
print('peak', round(peak, 1), 'alerts', counter.alerts, 'events(reel t)', counter.events, flush=True)
for k in keys[::12]:
    print(f"{k/sfps:5.1f}s {smooth[k]:5.1f}% {status_for(smooth[k])} alerts={alerts_at[k]}")
metrics = {'source': 'Pexels 34720127 1920x1080 segment 1.2-12.7s once, no loop',
           'peak_flame_pct_of_stove_zone': round(peak, 1), 'alerts': counter.alerts,
           'alert_events_reel_t': counter.events, 'duration_s': DUR,
           'method': 'HSV flame pixels in calibrated stove zone, median smoothed'}
json.dump(metrics, open(f'{OUT}/metrics.json', 'w'), indent=1)

total = int(FPS * DUR)
writer = cv2.VideoWriter(f'{OUT}/_silent.mp4', cv2.VideoWriter_fourcc(*'mp4v'), FPS, (W, H))
cover, check = None, {}
for i in range(total):
    t = i / FPS; fi = min(int(t * sfps), len(frames) - 1); f = frames[fi]
    dk = max([k for k in keys if k <= fi], default=0)
    pct, box = smooth[dk], raw[dk][1]
    status, alerts = status_for(pct), alerts_at[dk]
    col = GREEN if status == 'NORMAL' else AMBER if status == 'WARNING' else RED
    bg = cv2.GaussianBlur(cv2.resize(f, (W, H)), (61, 61), 0); bg = (bg * 0.35).astype(np.uint8)
    canvas = Image.fromarray(cv2.cvtColor(bg, cv2.COLOR_BGR2RGB))
    full = Image.fromarray(cv2.cvtColor(cv2.resize(f, (FW, FH), interpolation=cv2.INTER_CUBIC), cv2.COLOR_BGR2RGB))
    canvas.paste(full, (0, FY)); d = ImageDraw.Draw(canvas, 'RGBA')
    d.rectangle([0, FY, W, FY + 4], fill=col); d.rectangle([0, FY + FH - 4, W, FY + FH], fill=col)
    # stove zone outline (960-coords -> canvas)
    zx1, zy1 = ROI[0] * 2 * SC, FY + ROI[1] * 2 * SC
    zx2, zy2 = ROI[2] * 2 * SC, FY + ROI[3] * 2 * SC
    d.rectangle([zx1, zy1, zx2, zy2], outline=AMBER + (160,), width=3)
    text(d, (zx1 + 10, zy2 - 42), 'STOVE ZONE', 28, fill=AMBER)
    if box:
        x1, y1 = box[0] * 2 * SC, FY + box[1] * 2 * SC
        x2, y2 = min(box[2] * 2 * SC, 1076), FY + min(box[3] * 2 * SC, FH - 6)
        if x2 - x1 > 30 and y2 - y1 > 30:
            d.rectangle([x1, y1, x2, y2], outline=col, width=6)
            lx = max(80, min(820 - 150, x1)); ly = max(FY + 14, y1 - 52)
            d.rounded_rectangle([lx, ly, lx + 150, ly + 46], 10, fill=col)
            text(d, (lx + 75, ly + 23), 'FLAME', 32, fill=(10, 10, 10), anchor='mm')
    text(d, (80, 258), 'FLAME TOO BIG?', 64, fill=(255, 70, 70))
    text(d, (80, 334), 'CAMERA ALERTS.', 64)
    chip = {'NORMAL': 'WATCH THE FLAME...', 'WARNING': 'FLAME GROWING!',
            'ALERT': 'ALERT: FLAME TOO BIG'}[status]
    d.rounded_rectangle([80, 418, 820, 486], 18, fill=col)
    text(d, (450, 452), chip, 40, fill=(10, 10, 10), anchor='mm')
    d.rounded_rectangle([80, 1190, 820, 1485], 24, fill=(10, 14, 20, 225), outline=col, width=3)
    text(d, (115, 1222), 'FLAME SIZE', 44, fill=(255, 160, 90))
    text(d, (775, 1214), f'{pct:.0f}%', 64, fill=(255, 160, 90), anchor='ra')
    text(d, (115, 1298), 'STATUS', 42, fill=(200, 210, 220))
    text(d, (775, 1298), status, 52, fill=col, anchor='ra')
    text(d, (115, 1368), 'ALERTS', 44, fill=(255, 120, 120))
    text(d, (775, 1368), str(alerts), 52, fill=RED, anchor='ra')
    text(d, (115, 1438), 'For restaurants  •  Muneer Ul Hassan', 29, fill=(200, 210, 220))
    if i == int(FPS * 9.5): cover = canvas.copy()
    for sec in (2, 5, 8, 10):
        if i == int(FPS * sec): check[sec] = canvas.copy()
    writer.write(cv2.cvtColor(np.array(canvas), cv2.COLOR_RGB2BGR))
writer.release()
cover.save(f'{OUT}/kitchen_flame_cover.jpg', quality=92)
tile = Image.new('RGB', (1080, 480), (0, 0, 0))
for j, sec in enumerate((2, 5, 8, 10)): tile.paste(check[sec].resize((270, 480)), (j * 270, 0))
tile.save(f'{OUT}/check_tile.jpg', quality=90)
sz = check[10].copy(); ImageDraw.Draw(sz).rectangle([60, 240, 900, 1500], outline=(0, 255, 0), width=6)
sz.save(f'{OUT}/safezone_check.jpg', quality=90)

VO = ("Wait. Watch the flame. Small, then suddenly huge. "
      "The camera measures the fire every second, and alerts the manager "
      "before it spreads. Two flare-ups. Both caught live.")
async def tts():
    import edge_tts, ssl, edge_tts.communicate as ec
    ec.SSL_CTX = ssl.create_default_context(cafile=os.environ.get('SSL_CERT_FILE'))
    await edge_tts.Communicate(VO, 'en-US-GuyNeural', rate='+8%', pitch='-8Hz',
        proxy=os.environ.get('https_proxy') or os.environ.get('HTTPS_PROXY')).save(f'{OUT}/_vo.mp3')
if not os.path.exists(f'{OUT}/_vo.mp3'): asyncio.run(tts())
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', f'{OUT}/_silent.mp4', '-i', f'{OUT}/_vo.mp3',
 '-stream_loop', '-1', '-i', BED, '-filter_complex',
 '[1:a]adelay=300|300,volume=1.05[vo];[2:a]volume=0.55[m];[vo][m]amix=inputs=2:duration=first:dropout_transition=0,loudnorm=I=-16:TP=-1.5:LRA=11[a]',
 '-map', '0:v', '-map', '[a]', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-r', '30', '-b:v', '8M',
 '-c:a', 'aac', '-t', str(DUR), f'{OUT}/kitchen_flame_reel.mp4'], check=True)
print('done peak', round(peak, 1), 'alerts', counter.alerts, counter.events)
