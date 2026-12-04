import cv2
import numpy as np
import os

p = r'C:\Users\anass\AppData\Local\Temp\opencode\yt\9bLERxNZ6CU.f401.mp4'
out = r'C:\dev\game\comparaisons\gta6_ref'
os.makedirs(out, exist_ok=True)

cap = cv2.VideoCapture(p)
n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
fps = cap.get(cv2.CAP_PROP_FPS)
print('frames', n, 'fps', fps, 'duree_s', round(n / fps, 1))

for i, t in enumerate(np.linspace(0.05, 0.95, 6)):
    cap.set(cv2.CAP_PROP_POS_FRAMES, int(n * t))
    ret, frame = cap.read()
    if not ret:
        continue
    cv2.imwrite(os.path.join(out, 'frame_%d.jpg' % i), frame)
    b, g, r = frame[:, :, 0].mean(), frame[:, :, 1].mean(), frame[:, :, 2].mean()
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    print(i, 'RGB', round(r, 1), round(g, 1), round(b, 1),
          'sat', round(hsv[:, :, 1].mean(), 1),
          'val', round(hsv[:, :, 2].mean(), 1))
cap.release()
