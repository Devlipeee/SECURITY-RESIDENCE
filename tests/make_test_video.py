"""Gera vídeo público de ensaio; não é prova de vida. Requer scikit-image opcional."""
from pathlib import Path
import cv2
from skimage import data

frame = cv2.resize(cv2.cvtColor(data.astronaut(), cv2.COLOR_RGB2BGR), (640, 640))
destination = Path('camera-teste.y4m').resolve()
with destination.open('wb') as output:
    output.write(b'YUV4MPEG2 W640 H640 F10:1 Ip A1:1 C420jpeg\n')
    for _ in range(3):
        output.write(b'FRAME\n')
        output.write(cv2.cvtColor(frame, cv2.COLOR_BGR2YUV_I420).tobytes())
print(destination)
