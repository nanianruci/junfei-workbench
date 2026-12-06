"""Make contact sheets for visual review; frames are not approved listing assets."""
from pathlib import Path
import cv2
from PIL import Image, ImageDraw

ROOT=Path(__file__).resolve().parents[1]/'outputs/chizhe-952542058876-50x100'
for number in (1,2):
    cap=cv2.VideoCapture(str(ROOT/f'source/supplier-video-{number}.mp4'))
    fps=cap.get(cv2.CAP_PROP_FPS)
    duration=cap.get(cv2.CAP_PROP_FRAME_COUNT)/fps
    sheet=Image.new('RGB',(1200,1100),'white'); draw=ImageDraw.Draw(sheet)
    out=ROOT/f'video-{number}-frames';out.mkdir(exist_ok=True)
    for i,t in enumerate([1,duration*.15,duration*.28,duration*.40,duration*.53,duration*.65,duration*.77,duration*.88,duration-1]):
        cap.set(cv2.CAP_PROP_POS_MSEC,t*1000)
        ok,bgr=cap.read()
        if not ok:continue
        image=Image.fromarray(cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB))
        image.save(out/f'{i+1:02d}-{t:.1f}s.png')
        image.thumbnail((390,330)); x=(i%3)*400;y=(i//3)*365
        draw.text((x+5,y+5),f'Video {number} - {t:.1f}s',fill='black')
        sheet.paste(image,(x,y+25))
    cap.release();sheet.save(ROOT/f'video-{number}-contact.jpg')
    print(f'video {number}: {duration:.1f}s; contact sheet saved')
