from PIL import Image, ImageDraw, ImageFont
import sys
im=Image.new('RGB',(1360,1050),'#f4f6fa');d=ImageDraw.Draw(im)
def F(n,b=False):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+('Bold' if b else 'Regular')+'.ttc',n,index=3)
def t(x,y,s,n=28,b=False,c='#18304a'):d.text((x,y),s,fill=c,font=F(n,b),anchor='lt')
P={'done':('#e3f4eb','#338570','#11604a'),'now':('#dbeaff','#2464e8','#1d4ca4'),'wait':('#fff0dc','#c47e24','#7b460d'),'next':('#fff','#aebccd','#485d70')}
def b(x,y,w,h,s,z='',mode='next'):
 bg,border,fg=P[mode];d.rounded_rectangle((x,y,x+w,y+h),17,fill=bg,outline=border,width=3 if mode=='now' else 2)
 t(x+15,y+12,s,26,True,fg)
 if z:t(x+15,y+48,z,19,False)
def A(x,y,X,Y,blue=False):
 c='#2464e8' if blue else '#788b9f';m=(y+Y)//2;d.line((x,y,x,m,X,m,X,Y-6),fill=c,width=4 if blue else 2)
 d.polygon([(X-6,Y-7),(X+6,Y-7),(X,Y)],fill=c)
d.rectangle((0,0,1360,130),fill='#132c47')
t(48,24,'Project Needle｜現在走到哪',42,True,'#fff')
t(50,83,'沿用 Ink/Stitch 產針；先證明 EMB 可編輯，不等功能重做完。',21,False,'#d6e7ff')
for x,k,s in [(48,'done','已驗證'),(235,'now','目前走到'),(448,'wait','待前提'),(657,'next','下一步')]:
 bg,border,fg=P[k];d.rounded_rectangle((x,151,x+27,178),6,fill=bg,outline=border,width=2);t(x+37,150,s,20,True,fg)
t(970,150,'整合基線：fb89594',19,False,'#475e70')
L,R,W=46,702,612
for x,s in [(L,'A  教材｜第一順位'),(R,'B  可編輯 EMB｜第二順位')]:t(x,213,s,31,True)
b(L,267,W,82,'有作者字幕？','有 → 直接匯入　｜　抽查五集未取得')
b(R,267,W,82,'Ink/Stitch 能直接寫 EMB？','不能 → 沿用排針，改測 SVG → Wilcom')
A(L+306,349,L+306,386,1);A(R+306,349,R+306,386,1)
b(L,386,W,82,'換路：播放來源 → 中文辨識＋關鍵畫面','正式音軌未取到；自製片已將音訊與畫面分開驗','done')
b(R,386,W,82,'三組對照已備妥','原生 EMB ／ SVG 轉物件 ／ DST 匯回','done')
A(L+306,468,L+306,507,1);A(R+306,468,R+306,507,1)
b(L,507,W,92,'目前：等可用的正式來源','找到 → 驗一小段；未找到 → 仍不算課程成果','now')
b(R,507,W,92,'目前：等 Wilcom 實測','看能否單選、改針距、重算、另存再開','now')
for x in [L,R]:
 A(x+306,599,x+147,647);A(x+306,599,x+465,647)
b(L,647,295,80,'通過 → 批次整理','原音＋原畫能回查')
b(L+317,647,295,80,'未過 → 換方法','重測轉錄或補畫面')
b(R,647,295,80,'通過 → 接輸出','舊版另驗')
b(R+317,647,295,80,'未過 → 查橋接','保留 SVG／DST')
t(47,771,'可同時做，不必等教材',29,True)
arg=sys.argv[1] if len(sys.argv)>1 else '0'
dst=sys.argv[2] if len(sys.argv)>2 else '0'
b(46,823,406,98,'Studio 介面','單孔、選物件、拖點、復原：Linux 已驗','done')
if dst=='1':
 b(477,823,406,98,'DST 孔角','底色切角已歸零；仍擋試繡包','done')
else:
 b(477,823,406,98,'DST 孔角','檢查可攔截；正驗精確針路','now')
if arg=='1':
 b(908,823,406,98,'Windows 試繡','雲端預檢已過；仍待實機','wait')
else:
 b(908,823,406,98,'Windows 試繡','驗收入口準備中；未實機','now')
t(47,975,'藍框是下一個實際關卡，不是完成率。',22,True,'#194ca6')
out=sys.argv[3] if len(sys.argv)>3 else 'Project-Needle-決策流程.png'
im.save(out)
