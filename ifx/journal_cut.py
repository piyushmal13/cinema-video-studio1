"""A hand-directed example with a running ledger in the same position across cuts."""
ROWS=[
("Seven wins. So why are you down?", "SEVEN WINS.", "STILL DOWN?", "7 / 10"),
("Say you take ten trades, before fees.", "TEN TRADES", "Before fees", "10"),
("You make ten dollars on each winner.", "SEVEN WINS", "$10 each", "+$70"),
("Seven wins put you up seventy bucks.", "7 x $10", "Total won", "+$70"),
("The catch? Each loss costs you thirty.", "THREE LOSSES", "$30 each", "-$90"),
("Three of those wipe out ninety dollars.", "3 x $30", "Total lost", "-$90"),
("You're twenty dollars down, even with seven wins.", "$70 minus $90", "Net result", "-$20"),
("Check your journal. How big is your average loss compared to a win?", "AVERAGE LOSS", "Compared to a win", "$10 / $30"),
("Follow I F X Trades for more breakdowns.", "FOLLOW FOR MORE", "Trade breakdowns", "IFX")]
def plan():
    cues=[]
    for i,(line,a,b,h) in enumerate(ROWS):
        cues.append(dict(line=line,first=a,second=b,hero=h,shot='scene'+str(i),
            visual='brand' if i==8 else ('type','focus','tiles')[i%3],
            voice='am_michael',speed=1.,minimum=1.7,ledger=i))
    return dict(kind='custom',title='Seven wins, still down?',target=31,palette='silver',cues=cues)


def _rise(t):
    return 1-(1-min(1,max(0,t)))**4


def _ring(d,t):
    from .art import label,WHITE,MINT,GRAY
    from math import pi,cos,sin
    cx,cy=517,965
    start=-90+24*(1-_rise(t*1.8))
    for k in range(100):
        a=(start+3.6*k)*pi/180
        radius=342 if k%10 else 354
        d.line((cx+326*cos(a),cy+326*sin(a),cx+radius*cos(a),cy+radius*sin(a)),
               MINT if k<70 else '#51657b',3)
    for k in range(10):
        angle=start+36*k+1
        rect=(cx-302,cy-302,cx+302,cy+302)
        d.arc(rect,angle,angle+33,'#253443',50)
        if k<7:
            span=33*_rise((t-k*.045)*5)
            if span>=1:
                d.arc(rect,angle,angle+span,MINT,50)
    label(d,(cx,923),'70%',166,WHITE,740,'mm',431)
    label(d,(cx,1064),'WIN RATE',40,MINT,590,'mm')
    label(d,(cx,1420),'7 wins in 10 trades',58,GRAY,590,'mm')


def _tickets(d,t,i):
    from .art import label,WHITE,MINT,RED,GRAY
    for k in range(10):
        x=112+(k%5)*166
        y=660+(k//5)*258
        win=k<7
        known=i>=2 if win else i>=4
        reveal=(i==2 and win) or (i==4 and not win) or i==1
        p=_rise((t-(k if win or i==1 else k-7)*.044)*3.2) if reveal else 1
        y+=round(119*(1-p))
        face=known and p>.35
        color=(MINT if win else RED) if face else GRAY
        d.rounded_rectangle((x,y,x+145,y+220),radius=19,fill='#132635' if not face or win else '#381e28',outline=color,width=3)
        label(d,(x+73,y+46),f'{k+1:02d}',30,color,550,'mm')
        d.line((x+17,y+83,x+128,y+83),color,2)
        if face:
            label(d,(x+73,y+150),'+10' if win else '-30',53,WHITE,740,'mm',115)
        else:
            d.line((x+50,y+150,x+96,y+150),GRAY,4)
    label(d,(518,1345+round(72*(1-_rise(t*2)))),('10 trades','7 x $10','3 x $30')[(1,2,4).index(i)],
          118,WHITE if i==1 else MINT if i==2 else RED,720,'mm',811)


def _comparison(d,i,t):
    from .art import label,WHITE,MINT,RED,GRAY
    # Both tracks share a zero baseline and a fixed width per $10.
    sizes=(1,3) if i==7 else (7,9)
    width=252 if i==7 else 84
    for row,amount in enumerate(sizes):
        if row and i==3:
            break
        y=652+row*286
        color=(MINT,RED)[row]
        word=('Average win','Average loss')[row] if i==7 else ('Won','Lost')[row]
        label(d,(140,y),word,50,GRAY,540)
        label(d,(894,y),f'${amount*10}',66,color,715,'rm')
        for k in range(max(sizes)):
            x=140+k*width
            d.rounded_rectangle((x,y+69,x+width-7,y+161),radius=10,fill='#203142')
            if k<amount:
                p=1 if i==5 and not row else _rise((t-row*.09-k*.037)*4.4)
                length=round((width-7)*p)
                if length>0:
                    d.rounded_rectangle((x,y+69,x+length,y+161),radius=min(10,length//2),fill=color)
    if i==6 and t>.48:
        y=1148+round(42*(1-_rise((t-.48)*5)))
        d.line((728,y-25,728,y,889,y,889,y-25),RED,5)
        label(d,(807,y+43),'$20 gap',37,RED,650,'mm')
    text={3:'+$70',5:'-$90',6:'-$20',7:'3x as big'}[i]
    label(d,(518,1360+round(80*(1-_rise((t-.2)*3)))),text,155,
          MINT if i==3 else WHITE if i==7 else RED,760,'mm',810)


def draw(d,cue,t):
    from .art import label,GRAY,MINT,RED
    i=cue['ledger']
    label(d,(519,205),'IFX TRADES    /    EXAMPLE BEFORE FEES',29,GRAY,520,'mm')
    if i==0:
        _ring(d,t)
    elif i in (1,2,4):
        _tickets(d,t,i)
    else:
        _comparison(d,i,t)
    d.line((120,1550,916,1550),'#344254',5)
    d.line((120,1550,120+round(796*(i+t)/9),1550),MINT if i<4 else RED,5)
