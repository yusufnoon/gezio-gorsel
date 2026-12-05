# Mobil önizleme (04.12): Reels karelerinin üstüne Instagram arayüzü (geri tuşu, sağ butonlar, kullanıcı adı/açıklama) çizer.
# Kullanım: python mobil_onizleme.py <kimlik> 1.0,9.0,12,16.5,22,27 cikti.jpg
import subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
F='sablon/font/'
import glob
def font(sz, w='SemiBold'):
    c=glob.glob(F+f'*Inter*{w}*')+glob.glob(F+'*Inter*')
    return ImageFont.truetype(c[0], sz)
def ui(im):
    W,H=im.size; o=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(o)
    # üst gölge + çubuk
    g=Image.new('RGBA',(W,H),(0,0,0,0)); gd=ImageDraw.Draw(g)
    for y in range(0,260): gd.line((0,y,W,y),fill=(0,0,0,int(90*(1-y/260))))
    for y in range(1480,H): gd.line((0,y,W,y),fill=(0,0,0,int(150*((y-1480)/(H-1480)))))
    o.alpha_composite(g)
    wh=(255,255,255,240)
    d.line([(78,118),(52,148),(78,178)],fill=wh,width=7)                     # geri
    d.text((112,148),'Reels',font=font(46,'Bold'),fill=wh,anchor='lm')
    d.rounded_rectangle((968,122,1030,172),12,outline=wh,width=5); d.ellipse((986,134,1012,160),outline=wh,width=4)  # kamera
    # sağ sütun
    for y,t in [(1150,'1.204'),(1300,'48'),(1440,'92'),(1570,'')]:
        d.ellipse((985,y-34,1045,y+26),outline=wh,width=5)
        if t: d.text((1015,y+52),t,font=font(28),fill=wh,anchor='mm')
    d.rounded_rectangle((982,1660,1048,1726),12,fill=(60,60,60,255),outline=wh,width=3)
    # alt: kullanıcı + açıklama + müzik
    d.ellipse((40,1616,100,1676),fill=(254,140,1,255)); d.text((118,1646),'geziobilet',font=font(34,'SemiBold'),fill=wh,anchor='lm')
    d.rounded_rectangle((300,1622,420,1670),12,outline=wh,width=3); d.text((360,1646),'Takip et',font=font(26),fill=wh,anchor='mm')
    d.text((40,1716),'Aralık soğuğundan kaçmak isteyenlere ✈ ... devamı',font=font(30,'Regular') if glob.glob(F+'*Inter*Regular*') else font(30),fill=wh,anchor='lm')
    d.text((40,1772),'♪ Gezio · orijinal ses',font=font(28),fill=wh,anchor='lm')
    d.rectangle((0,1840,W,H),fill=(0,0,0,255))
    for i,x in enumerate([108,324,540,756,972]): d.ellipse((x-24,1856,x+24,1904),outline=wh,width=4)
    im=im.convert('RGBA'); im.alpha_composite(o); return im.convert('RGB')
k=sys.argv[1]; times=[float(x) for x in sys.argv[2].split(',')]
ims=[]
for i,t in enumerate(times):
    p=f'/tmp/mk_{i}.png'; subprocess.run(['ffmpeg','-v','error','-y','-ss',str(t),'-i',f'docs/{k}/bilet_reel_pro.mp4','-frames:v','1',p])
    im=ui(Image.open(p).convert('RGB'))
    # telefon çerçevesi
    fr=Image.new('RGB',(1080+60,1920+60),(20,20,22)); fr.paste(im,(30,30)); ims.append(fr.resize((456,792),Image.LANCZOS))
S=Image.new('RGB',(456*len(ims)+20*(len(ims)-1),792),(255,255,255))
for i,im in enumerate(ims): S.paste(im,(i*476,0))
S.save(sys.argv[3],quality=90)
