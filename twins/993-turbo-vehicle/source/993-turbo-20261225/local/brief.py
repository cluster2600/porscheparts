from pathlib import Path
import json
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit

base=Path(__file__).resolve().parents[1]
profile=json.loads((base/'job/profile.json').read_text())
for fn, name in [('Arial','Body'),('Arial Bold','Bold'),('DIN Alternate Bold','Title')]:
    fm.registerFont(TTFont(name,'/System/Library/Fonts/Supplemental/'+fn+'.ttf'))
c=canvas.Canvas(str(base/'993-Turbo.pdf'),pagesize=A4)
c.setTitle("993 Turbo  /  Digital twin preparation")
c.setAuthor("Porscheparts  •  Private study")
W,H=A4
ink='#102937'
blue='#145C78'
grey='#425E6C'
red='#AD3E1D'
rule='#C3D2D7'
ice='#F0F6F7'
margin=40
def text(x,y,s,size=10,font='Body',color=ink,align='left'):
    width=fm.stringWidth(s,font,size)
    x-={'left':0,'center':0.5,'right':1}[align]*width
    assert x>=15 and x+width<W-15 and 15<y<H-10,(s,width)
    c.setFillColor(HexColor(color))
    c.setFont(font,size)
    c.drawString(x,H-y,s)
def line(x1,y1,x2,y2,color=rule,lw=0.7):
    c.setStrokeColor(HexColor(color))
    c.setLineWidth(lw)
    c.line(x1,H-y1,x2,H-y2)
def panel(x,y,w,h,col=ice):
    c.setFillColor(HexColor(col))
    c.rect(x,H-y-h,w,h,fill=1,stroke=0)
def para(x,y,s,width=512,size=10.5,step=15,color=grey):
    for row in simpleSplit(s,'Body',size,width):
        text(x,y,row,size,'Body',color)
        y+=step
    return y
def page(num,section,title,sub):
    panel(40,32,17,5,red)
    text(66,38,'993 TURBO    /    '+section,9,'Bold',blue)
    text(555,38,'PRIVATE    •    25 DEC 2026',8.5,'Bold',grey,'right')
    text(40,86,title,31,'Title')
    assert para(40,111,sub,size=11,step=16)<154
    line(40,790,555,790)
    text(40,809,'PORSCHEPARTS     /     CH 1PF316     /     DOCUMENTARY STUDY',8,'Bold',grey)
    text(555,809,'%02d   /   03'%num,9,'Bold',red,'right')
def title(y,s):
    text(40,y,s,17,'Title')
def block(y,label,s,limit=4):
    line(40,y-14,555,y-14)
    text(40,y,label,10,'Bold',blue)
    end=para(166,y,s,389,10.2,14)
    assert end<=y+limit*14,(label,end-y)
def link(x,y,label,url):
    text(x,y,label,9,'Bold',blue)
    w=fm.stringWidth(label,'Bold',9)
    line(x,y+3,x+w,y+3,blue,.5)
    c.linkURL(url,(x,H-y-6,x+w,H-y+10),relative=0,thickness=0)
page(1,'VEHICLE DATUM','The 993 Turbo reference frame','The Swiss 1PF316 approval and the French Porsche handbook agree on the four main dimensions. This frame locates the nominal axles for a stock road Turbo on 18-inch summer wheels.')
d=profile['envelope_mm']
panel(40,151,515,309)
text(54,172,'PLAN   /   GROUND PROJECTIONS',8.5,'Bold',blue)
text(540,172,'mm     •     FRONT  +X  →',9,'Bold',red,'right')
scale=395/d['length']
left=98
right=left+395
rear=left+scale*d['rear_overhang']
front=right-scale*d['front_overhang']
cy=312
half=scale*d['width']/2
top=cy-half
bottom=cy+half
for a,b,u,v in [(left,top,right,top),(left,bottom,right,bottom),(left,top,left,bottom),(right,top,right,bottom)]:line(a,b,u,v,blue,1.35)
c.setDash([4,3])
line(left-9,cy,right+9,cy,grey,.65)
c.setDash([])
for x,axle in [(front,'front'),(rear,'rear')]:
    track=profile['summer'][axle]['track_mm']
    dy=track/2*scale
    line(x,cy-dy,x,cy+dy,red,1.6)
    for y in (cy-dy,cy+dy):
        line(x-10,y,x+10,y,red,3)
    text(x+8,cy-9,f'{track:,}',10,'Bold',red)
    text(x+8,cy+17,axle.upper(),8,'Bold',grey)
for a,b,s in [(left,rear,'1,050'),(rear,front,'2,272 wheelbase'),(front,right,'923')]:
    line(a,198,b,198,grey)
    for x in (a,b):line(x,193,x,top-4,grey)
    text((a+b)/2,193,s,9,'Bold',grey,'center')
line(left,418,right,418,grey)
for x in (left,right):line(x,bottom+3,x,423,grey)
text((left+right)/2,434,'4,245 overall',10,'Bold',blue,'center')
line(512,top,512,bottom,grey)
for y in (top,bottom):line(right+5,y,517,y,grey)
text(531,cy+3,'1,795',9,'Bold',blue,'center')
text(55,cy+4,'+Y ↑',9,'Bold',blue)
title(495,'What the drawing fixes')
block(531,'Ground frame','The origin lies below the centre of the front axle. X points forward, Y left and Z up. The nose sits at +923 mm, the tail at −3,322 mm and the roof limit at 1,285 mm. The rectangle shows overall limits only.')
block(597,'Summer wheels','The front track is 1,411 mm with 8J × 18 ET52 wheels. The rear is 1,504 mm with 10J × 18 ET40 wheels. Each orange bar spans the nominal track. Hub height and wheel mounting planes remain unknown.')
block(665,'Mass and load','The handbook gives 1,500 kg at DIN kerb and 1,575 kg including 75 kg under the European convention. The 100 mm ground clearance applies at 1,840 kg gross. It cannot locate the floor in this view.')
line(40,718,555,718)
text(40,739,'Porsche WKD 993 030 96   /   pp. 129, 131–132',9,'Bold',grey)
link(40,760,'Swiss type approval 1PF316','https://www.dauto.ch/de/typenscheine/1pf316-porsche-911-turbo')
link(200,760,'Porsche PET, pp. 286–287','https://files.porsche.com/f/332100/f97ce31af4/kat017-e-911-98-katalog.pdf#page=286')
link(363,760,'Porsche Classic tyre table, p. 10','https://files.porsche.com/f/332100/4b3ae76046/summer-tyres-classic-20210924-schwarz-en.pdf#page=10')
c.showPage()
page(2,'ENGINEERING PLAN','From dimensions to installed parts','Start with the body and suspension datums. Each subsystem needs a measured connection to that frame before a clearance or installation check can be meaningful.')
title(166,'Available now')
block(200,'Vehicle','The catalogue has 25 records tagged 993_Turbo, including concepts. All nine 993 twin records lack vehicle transforms. The three tagged explicitly for Turbo have 13 interfaces awaiting evidence.')
block(266,'Engine','The separate M64/60 scene represents 56 of 57 bill-of-materials lines. Its 62 items comprise 44 arbitrary markers, seven boxes and 11 documentary proxies. None positions the engine in the car.')
block(331,'Operation','The synthetic fan replay made 82 advances and 43 holds. Injected slip caused one rollback at 125 s, then 45 quarantined states. This tests the software response. Real airflow remains unknown.')
title(401,'Order of work')
for i,(label,body) in enumerate([
 ('01   Body','Identify one anonymous car and build specification. Obtain a licensed shell and surveyed axle and suspension points with scale, loading, uncertainty and independent control points.'),
 ('02   Running gear','Resolve hub faces, bores, fastener seats, brake envelopes and suspension travel at all four corners. Compare observed positions with the independent ground references.'),
 ('03   Powertrain','Locate the crank axis and flywheel plane with a clocking feature. Trace bracket 993 115 103 52 through carrier 993 115 021 53 and both mounts to the shell. Verify the AWD connections separately.'),
 ('04   Correlation','Resolve both K16 banks and the fan housing. Freeze sensor locations, calibration, timing and test limits before any held-out comparison. Require separate mesh, solver and engineering review.')]):
    block(434+i*66,label,body)
panel(40,684,515,82,'#FCF1EC')
text(54,705,'Keep the 1995 brochure separate',11,'Bold',red)
assert para(54,724,'The UK brochure gives 4,247 × 1,792 × 1,290 mm. It also differs on gears 3, 5 and 6. The Swiss profile uses the matching handbook dimensions. All six PET G64.51 gear pairs reproduce the handbook ratios to two decimals.',485,10,14)<774
c.showPage()
page(3,'WORKSTATION','Docker passed both checks','On 25 December the test workstation ran a CUDA calculation on the RTX 4080, then reproduced the 993 Turbo reference results in a separate CPU container.')
panel(40,150,515,72)
text(55,171,'WINDOWS     /     DOCKER ENGINE 29.10.1     /     WSL 2     /     LINUX X86-64',9,'Bold',blue)
text(55,193,'9 layout checks     •     25 invalid cases rejected     •     3 hashes matched',13,'Bold',ink)
text(55,211,'The pilot exited successfully. The Mac holds the results and the workstation receipt.',9.8,'Body',grey)
title(257,'What ran on the workstation')
for i,(label,body) in enumerate([
 ('01   GPU access','The default GPU request failed when Docker could not mount DisplayDriverExt.dll. Selecting --gpus all,driver=nvidia.runtime-hook for the probe worked without changing the workstation settings.'),
 ('02   CUDA','The container identified the GeForce RTX 4080. A single CUDA thread added two input values, 19 and 23. The host read back 42. This confirms compute access with NVIDIA driver 621.47.'),
 ('03   993 pilot','The Windows launcher verified the package and streamed it to a separate container with one CPU, 512 MiB of memory and 64 MiB of temporary space. It had no GPU, external network or host folder.'),
 ('04   Comparison','The vehicle scene, engine layer and synthetic fan policy each matched their Mac SHA-256 reference. The entire four-line result also matched. The Porsche documents and scans stayed on the Mac.'),
 ('05   Cleanup','Both test containers were absent after exit. The temporary Python image was removed. A second inventory matched all original image IDs and tags. Docker and WSL kept running.')]):
    block(292+i*66,label,body)
title(641,'What the checks establish')
assert para(40,665,'This run confirms Docker GPU access and reproducible software output. Vehicle fit, real airflow and sustained GPU performance remain unverified. Windows and Docker may retain routine records or paged data. Use project-owned hardware if the job requires zero traces.',512,10.5,15)<738
link(40,745,'Docker guidance on temporary storage','https://docs.docker.com/engine/storage/tmpfs/')
text(40,766,'See reference/workstation.txt for the receipt and README.md for the repeat procedure.',9.5,'Body',grey)
c.showPage()
c.save()
