"""Gold price lesson. Exposure, quote and P/L share one illustrated price path."""
from math import sin, pi
from PIL import Image, ImageDraw
from .art import WHITE,GRAY,GOLD,MINT,RED,label


def engraving():
    im=Image.new('RGB',(820,1460))
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((71,74,749,1386),43,outline='#ccc',width=7)
    for y,text,size in [(242,'FINE GOLD',82),(610,'Au',368),(895,'999.9',136),(1204,'1 TROY OZ',79)]:
        label(d,(410,y),text,size,WHITE,690,'mm')
    d.line((235,1040,585,1040),WHITE,6)
    return im


def rise(t):
    t=min(1,max(0,t))
    return t*t*(3-2*t)


def chart(d,t):
    # The last close is exactly five dollars below entry.
    prices=[2398,2398.4,2397.8,2398.7,2399.4,2399,2399.7,2400,2399.7,2399.9,
            2399.2,2398.5,2398.8,2397,2396.8,2397.2,2396.1,2395]
    progress=7*rise(t*3.3)+10*min(1,max(0,(t-.39)/.39))
    last=prices[0]
    for j in range(7):
        y=685+104*j
        d.line((88,y,950,y),'#60657965',2)
        label(d,(951,y-23),str(2400-j),27,GRAY,500,'rm')
    for j,(o,c) in enumerate(zip(prices,prices[1:])):
        if j>=progress:
            break
        k=min(1,progress-j)
        last=o+(c-o)*k
        x=120+44*j
        y=685+(2400-last)*104
        old=685+(2400-o)*104
        col=MINT if c>o else RED
        a,b=sorted((old,y))
        d.line((x,a-21*k,x,b+14*k),col,3)
        d.rounded_rectangle((x-12,a,x+12,b+1),3,col)
    if progress>=7:
        for x in range(390,851,23):
            d.line((x,685,x+12,685),GOLD,2)
        label(d,(388,599),'LONG  •  2,400',32,GOLD,610,'mm')
    if progress>=17:
        d.line((852,685,852,1205),RED,3)
        for y in (685,1205):
            d.line((840,y,864,y),RED,3)
        label(d,(516,1462),'−$5  /  oz',101,RED,650,'mm')
    label(d,(518,416),f'${last:,.2f}',143,WHITE if progress<=7 else RED,640,'mm')


def lesson(s,d,v,t,time):
    def write(y,text,size,color=WHITE,x=520,weight=620):
        label(d,(x,y),text,size,color,weight,'mm',875)
    def bar(x,y,w,angle=0,yaw=0,pitch=7,z=0):
        s.draw('bullion','gold',x,y,z,w,w*1.78,w*.21,(pitch,yaw,angle),2*t-.9,(1,.67,.19))
    p=rise(3.1*t)
    float_y=11*sin(time*3)
    if v=='ingot':
        bar(518+90*(1-p),1034+float_y,423+72*(1-p),-11+10*t,-25+32*p+7*t,-10+13*t)
        write(361+65*(1-p),'Gold drops',116)
        if t>.28:
            write(493+60*(1-rise(6*(t-.28))),'five dollars.',123,GOLD)
    elif v=='exposure':
        write(379,'Did you lose',106)
        for j in range(2):
            q=rise((t-.09-.37*j)*5)
            if q:
                x=287+j*461
                write(646+35*(1-q),['$5','$50?'][j],159,[WHITE,GOLD][j]+f'{round(255*q):02x}',x)
                for k in range(1 if not j else 5):
                    bar(x+(k-2)*46*j,1074+float_y+100*(1-q)-23*k,197*q,10*k-18,18*sin(time),12,-(4-k)*14)
        if t>.38:
            write(654,'or',41,GRAY)
    elif v=='quote':
        write(338,'GOLD TRADING    /    DAY 01',39,GOLD)
        write(575,'XAU',189,GOLD,299)
        write(575,'/',114,GRAY)
        write(575,'USD',189,WHITE,745)
        q=rise((t-.34)*3)
        bar(512,1100+float_y,303+68*(1-p),12-28*p,30-38*p+12*t)
        if q:
            d.line((299,712,299,712+309*q),GOLD,3)
            write(1092,'GOLD',41,GOLD,229)
    elif v=='tape':
        write(366,'XAU / USD',141)
        write(531,'An illustrative quote',51,GRAY)
        bar(275,957+float_y,206,-15,32*t-16)
        write(955,'=',84,GRAY,472)
        write(955+60*(1-p),'$2,400',123,GOLD,744)
        write(1390,'US dollars per troy ounce',60)
    elif v=='fall':
        chart(d,t)
    elif v in ('single','ten'):
        n=1 if v=='single' else 10
        write(334,'LONG EXPOSURE    /    BEFORE COSTS',32,GRAY)
        write(500,f'{n} oz  ×  −$5',112)
        for j in range(n):
            k=rise((t-j*.044)*6)
            x=516 if n==1 else 185+166*(j%5)
            y=935 if n==1 else 802+267*(j//5)
            if k>0: bar(x,y+float_y+100*(1-k),(284 if n==1 else 132)*k,-7+7*t,20*sin(time+j*.19),7)
        q=rise((t-.55)*5)
        if q:
            write(1422+68*(1-q),f'−${n*5}',186,RED+f'{round(255*q):02x}')
    elif v=='size':
        write(346,'Check the',99)
        write(462,'contract size.',107,GOLD)
        y=702+224*(1-p)
        d.rounded_rectangle((95,y,950,y+572),42,'#12161E',outline='#41454E',width=3)
        label(d,(154,y+94),'XAUUSD',62,WHITE)
        label(d,(892,y+94),'SYMBOL DETAILS',28,GRAY,500,'rm')
        d.line((145,y+164,897,y+164),'#444751',2)
        q=rise((t-.28)*3)
        d.rounded_rectangle((126,y+198,920,y+367),23,'#272629',outline=GOLD if q else GRAY,width=3)
        label(d,(160,y+279),'Contract size',43,WHITE)
        label(d,(877,y+279),'oz / lot',54,GOLD,630,'rm')
        label(d,(162,y+465),'Check your broker’s specification.',39,GRAY)
        x=917-133*q
        cy=y+552-219*q
        if .53<t<.78:
            r=32+309*(t-.53)
            d.ellipse((x-r,cy-r,x+r,cy+r),outline=GOLD,width=4)
        d.polygon([(x,cy),(x+60,cy+41),(x+31,cy+43),(x+18,cy+68)],WHITE)
        write(1440,'Lot sizes can vary.',60)
    else:
        write(390,'Save this for practice.',83)
        s.draw('badge','logo',519,906+float_y,130*(1-p),496,496,65,(18*(1-p),-66*(1-p)+6,0),2.5*t-1)
        write(1352,'IFXTrades.com',82,GOLD)
        write(1471,'Gold trading     /     Day 01',42,GRAY)
