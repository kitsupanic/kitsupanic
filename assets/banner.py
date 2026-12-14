"""Builds assets/banner.svg: simulates the chain reaction, then bakes it into CSS keyframes.
Run from anywhere: uv run --with pillow --with fonttools --with brotli python assets/banner.py
Needs the kitsupanic-site and hahakigami-site checkouts next to this repository."""
import base64,io,math,random
from pathlib import Path
from PIL import Image,ImageChops,ImageDraw,ImageFilter
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen
G=str(Path(__file__).resolve().parents[2])+'/'
f=TTFont(G+'kitsupanic-site/public/fonts/mona-sans-latin.woff2')
f=instantiateVariableFont(f,{a.axisTag:(800 if a.axisTag=='wght' else a.defaultValue) for a in f['fvar'].axes})
gs=f.getGlyphSet(); cm=f.getBestCmap(); upm=f['head'].unitsPerEm
word='kıtsupanıc'; names=[cm[ord(c)] for c in word]
TR=-.02*upm
adv=[gs[n].width+TR for n in names]
def bounds(n):
    p=BoundsPen(gs); gs[n].draw(p); return p.bounds
W,H=1280,440
x=0;pos=[]
for a in adv: pos.append(x); x+=a
left=bounds(names[0])[0]; right=pos[-1]+bounds(names[-1])[2]
S=(W-2*56)/(right-left); BASE=372
xh=bounds(cm[ord('x')])[3]*S; XT=BASE-xh
X=lambda i:56+(pos[i]-left)*S
def box(i):
    b=bounds(names[i]); return X(i)+b[0]*S, X(i)+b[2]*S
mid=lambda *i:(box(i[0])[0]+box(i[-1])[1])/2
LX=[mid(i) for i in range(10)]          # each letter is drawn around its own foot
letters=[]
for i,n in enumerate(names):
    sp=SVGPathPen(gs,ntos=lambda v:('%.1f'%v).rstrip('0').rstrip('.'))
    gs[n].draw(TransformPen(sp,(S,0,0,-S,X(i)-LX[i],0))); letters.append(sp.getCommands())

# spirit: key out its flat ground from the edges inward, keep the face
im=Image.open(G+'hahakigami-site/static/guardian-1440.webp').convert('RGB')
m=im.copy(); 
for c in [(0,0),(1439,0),(0,1439),(1439,1439)]: ImageDraw.floodfill(m,c,(255,0,255),thresh=34)
r,g,b=m.split(); key=ImageChops.multiply(ImageChops.multiply(r.point(lambda v:255*(v==255)),g.point(lambda v:255*(v==0))),b.point(lambda v:255*(v==255)))
mask=ImageChops.invert(key)
mask=mask.filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.GaussianBlur(1.2))
im.putalpha(mask); bb=im.getbbox(); im=im.crop(bb); im.thumbnail((440,440),Image.LANCZOS)
buf=io.BytesIO(); im.save(buf,'WEBP',quality=84)
sw=176; sh=sw*im.size[1]/im.size[0]
spirit=f'<image width="{sw}" height="{sh:.1f}" x="{-sw/2}" y="{-sh:.1f}" href="data:image/webp;base64,{base64.b64encode(buf.getvalue()).decode()}"/>'

fs=.42
fox='''<path fill="#ea7a14" d="M275 112Q280 107 287 112L405 210H550L670 112Q676 107 679 112V312L703 372L512 443H443L251 372L277 312Z"/>
<path fill="#c85f0e" d="M287 112L405 210L360 243L293 140ZM670 112L550 210L595 243L662 140ZM405 210H550L488 440H466Z"/>
<path fill="#14110a" d="M294 142L361 243L294 297ZM661 142L594 243L661 297ZM365 398V374a24 24 0 0 1 48 0V403ZM541 403V374a24 24 0 0 1 48 0V398Z"/>
<path fill="#fdeee0" d="M251 372L443 443L462 472H318L243 388ZM703 372L512 443L493 472H637L711 388Z"/>
<path fill="#14110a" d="M452 439H503Q514 441 510 452L497 472H458L443 452Q441 441 452 439Z"/>'''
paw=lambda x:f'<path fill="#ea7a14" stroke="#14110a" stroke-width="7" d="M{x} 462Q{x} 424 {x+38} 424H{x+80}Q{x+117} 424 {x+117} 462V475Q{x+117} 496 {x+97} 496Q{x+86} 496 {x+78} 489Q{x+70} 497 {x+58} 497Q{x+47} 497 {x+39} 489Q{x+31} 496 {x+20} 496Q{x} 496 {x} 475Z"/><path stroke="#b9560b" stroke-width="5" stroke-linecap="round" d="M{x+39} 470V486M{x+78} 470V486"/>'
foxx=mid(5,6)+10
hx=mid(1)-20; hs=.28
# tag's lowest point should float just above the stem, like a dot
hy=XT-16-658*hs
bs=.27; bx=mid(4)

# ---------- simulation ----------
T=10.1; DT=1/480; N=int(T/DT)+1; GR=1500
smooth=lambda a,b,t:(lambda u:u*u*u*(u*(6*u-15)+10))(min(1,max(0,(t-a)/(b-a))))
tr={}                                  # name -> list of (x,y,deg), one per step
def rec(n,x,y,r=0): tr.setdefault(n,[]).append((x,y,r))

# letters: masses on springs, tied to their neighbours, so a knock travels along the word
ly=[0.]*10; lv=[0.]*10
def letters_step():
    a=[]
    for i in range(10):
        c=sum(ly[j]-ly[i] for j in (i-1,i+1) if 0<=j<10)
        a.append(-520*ly[i]+900*c-7.5*lv[i])
    for i in range(10): lv[i]+=a[i]*DT; ly[i]+=lv[i]*DT

# hook: crane pivot, rope and a tag that swings on the hook
PY=-150; L0=hy-PY; th=0.; om=0.; ph=0.; phv=0.; lift=-74.; liftv=0.; mode='travel'
px=lambda t: hx+1120*(1-smooth(-.1,2.2,t))
# books: three spines fall; the outer two can rock on their outside feet
bw,bh=139*bs,446*bs; crit=math.atan(bw/bh)
spine=[dict(t=4.15,y=-330.,v=0.,down=False),dict(t=4.3,y=-330.,v=0.,down=False),dict(t=4.45,y=-330.,v=0.,down=False)]
rock=0.; rockv=0.; hit=None
# fox
fy=175.; fv=0.; paws=[[60.,0.],[60.,0.]]
# spirit
sx,sy,sxv,syv=LX[8]+330.,-60.,0.,0.; srot=0.; srv=0.; landed=False
SX=LX[8]
# crumbs shaken from above, resting on n, i and c until they are swept away
random.seed(7)
spots=[918,934,951,968,986,1004,1056,1076,1144,1159,1173,1187]
crumbs=[dict(x=float(x),y=-20.-random.random()*60,vx=0.,vy=0.,t=2.75+random.random()*.5,s=0,r=random.uniform(0,90),w=random.uniform(-260,260),k=random.uniform(5,8.5)) for x in spots]
on=lambda x:7 if x<1035 else 8 if x<1095 else 9
ev=[]
for k in range(N):
    t=k*DT
    letters_step()
    # hook
    ax=(px(t+DT)-2*px(t)+px(t-DT))/DT**2
    L=L0+lift
    damp=1.5 if t<3 else 2.6
    oma=-(2*GR*math.sin(th)+ax*math.cos(th)+2*liftv*om)/L-damp*om
    was=om; om+=oma*DT; th+=om*DT
    tipa=ax+L*oma*math.cos(th)
    phv+=(-(2*GR*math.sin(ph)+tipa*math.cos(ph))/62-3.2*(phv-om))*DT; ph+=phv*DT
    if t>2 and was*om<=0 and mode=='travel'   : mode='drop'; ev.append(('drop',t))
    if mode=='drop':
        liftv+=2100*DT; lift+=liftv*DT
        if lift>=16: ev.append(('knock',t)); lv[1]+=430; lv[0]+=150; lv[2]+=200; liftv*=-.42; mode='hang'; phv+=3.2
    elif mode=='hang': liftv+=(-150*lift-9*liftv)*DT; lift+=liftv*DT
    # the pivot is off-canvas; angle is positive when the load trails right
    hxn=px(t)+L*math.sin(th); hyn=PY+L*math.cos(th)
    rec('hook',hxn-hx,hyn-hy,-math.degrees(th)); rec('tag',0,0,-math.degrees(ph-th))
    # books
    for i,b in enumerate(spine):
        if t>=b['t']:
            b['v']+=GR*1.5*DT; b['y']+=b['v']*DT
            if b['y']>=0:
                if not b['down']: b['down']=True; lv[4]+=75; lv[3]+=20; lv[5]+=20; ev.append(('book%d'%i,t)); 
                if i==2 and hit is None: hit=0; rockv=2.6
                b['y']=0; b['v']*=-.22
    if hit is not None:
        R=math.hypot(bw,bh)/2; p2=3*GR*.62/(4*R)
        if rock!=0 or rockv!=0:
            sg=1 if rock>=0 else -1
            rockv+=-p2*math.sin(crit-abs(rock))*sg*DT; new=rock+rockv*DT
            if rock*new<0: rockv*=.62; ev.append(('clack',t)); lv[4]+=abs(rockv)*9
            if abs(rock)<.004 and abs(rockv)<.18: new=0; rockv=0
            rock=new
        if hit==0 and rock>=math.radians(34):       # reaches the fox's ear and gets shoved back
            hit=1; ev.append(('boop',t)); tb=t; fv+=250
            # just enough push to clear the balance point and come home
            rockv=-math.sqrt(2*p2*(1-math.cos(math.radians(34)-crit)))*1.0-.0
            rockv=-math.sqrt(rockv*rockv*1.0+.9)*1.12
    u=ly[4]; tilt=math.degrees
    rec('b0',0,spine[0]['y']+u,tilt(min(0,rock))); rec('b1',0,spine[1]['y']+u); rec('b2',0,spine[2]['y']+u,tilt(max(0,rock)))
    # fox: paws slap on, head follows; ducks when hit, then checks before coming back
    for j,(t0) in enumerate((3.2,3.36)):
        if t>t0:
            p=paws[j]; p[1]+=(-900*p[0]-34*p[1])*DT; p[0]+=p[1]*DT
    tgt=175
    if t>3.5: tgt=0
    if hit: tgt=178 if t<tb+.95 else 62 if t<tb+1.65 else 0
    kf,cf=(420,38) if tgt==178 else (130,17)
    fv+=(kf*(tgt-fy)-cf*fv)*DT; fy+=fv*DT
    rec('fox',0,fy+(ly[5]+ly[6])/2)
    rec('pawl',0,paws[0][0]*1.0+ly[5]); rec('pawr',0,paws[1][0]+ly[6])
    # spirit: arcs in over c, sweeps n to c in four strokes, hops home onto the i
    t0=6.8
    if t<t0+.75: gx,gy,w=1000,-34,52
    elif t<t0+1.95:
        q=(t-t0-.75)/1.2; gx=1000+150*q+22*math.sin(q*math.pi*8); gy=2; w=330
    elif t<t0+2.4: gx,gy,w=SX,-74,95
    else: gx,gy,w=SX,0,190
    if t>=t0:
        z=1.65 if w!=190 else 1.5
        sxv+=(w*(gx-sx)-z*math.sqrt(w)*sxv)*DT; syv+=(w*(gy-sy)-z*math.sqrt(w)*syv)*DT; sx+=sxv*DT; sy+=syv*DT
        if gy==0 and sy>=0 and not landed: landed=True; lv[8]+=95; ev.append(('land',t))
        srv+=(170*(max(-26,min(26,sxv*.045))-srot)-15*srv)*DT; srot+=srv*DT
    rec('spirit',sx-SX,sy+(ly[8] if landed else 0),srot)
    # crumbs
    for j,c in enumerate(crumbs):
        l=on(c['x'])
        if c['s']==0 and t>c['t']:
            c['vy']+=GR*DT; c['y']+=c['vy']*DT; c['r']+=c['w']*DT
            fl=XT-c['k']*.6+ly[l]
            if c['y']>=fl:
                c['y']=fl; c['vy']*=-.3; c['w']*=.4
                if abs(c['vy'])<40: c['s']=1
        elif c['s']==1:
            c['y']=XT-c['k']*.6+ly[l]
            if t0+.8<t and sx+60>c['x']: c['s']=2; c['vx']=random.uniform(300,620); c['vy']=random.uniform(-430,-230); c['w']=random.uniform(300,700)
        elif c['s']==2:
            c['vy']+=GR*DT; c['x']+=c['vx']*DT; c['y']+=c['vy']*DT; c['r']+=c['w']*DT
        rec('c%d'%j,min(c['x'],1400),min(c['y'],480),c['r'])
    for i in range(10):
        d=(ly[min(9,i+1)]-ly[max(0,i-1)])
        rec('l%d'%i,0,ly[i],max(-5,min(5,d*.22)))
assert all(c['s']==2 and tr['c%d'%j][-1][1]>H or tr['c%d'%j][-1][0]>W for j,c in enumerate(crumbs)), [ (c['x'],c['s']) for c in crumbs]
for e in ev: print('%-6s %.2f'%e)

# ease every track onto its resting pose over the last 0.4 s, so the film ends on the still
for n,v in tr.items():
    if n[0]=='c': continue
    for k in range(N):
        q=1-smooth(T-.4,T-.02,k*DT)
        if q<1: v[k]=tuple(a*q for a in v[k])

def bake(v,tol=(.3,.3,.22)):
    """Keep only the samples a straight line between neighbours cannot reproduce."""
    v=v[::4]; keep={0,len(v)-1}; st=[(0,len(v)-1)]
    while st:
        a,b=st.pop()
        if b-a<2: continue
        best,bi=1,None
        for i in range(a+1,b):
            q=(i-a)/(b-a); e=max(abs(v[i][c]-(v[a][c]+(v[b][c]-v[a][c])*q))/tol[c] for c in range(3))
            if e>best: best,bi=e,i
        if bi: keep.add(bi); st+=[(a,bi),(bi,b)]
    return [(i/(len(v)-1)*100,v[i]) for i in sorted(keep)]
num=lambda v,d=1:(f'%.{d}f'%v).rstrip('0').rstrip('.').replace('-0.','-.').replace('0.','.',1) if abs(v)<1 and round(v,d) else (f'%.{d}f'%v).rstrip('0').rstrip('.') if round(v,d) else '0'
css=[];tot=0
for n,v in tr.items():
    ks=bake(v); tot+=len(ks); body=''
    for p,(x,y,r) in ks:
        f_=f'translate({num(x)}px,{num(y)}px)' if round(x,1) or round(y,1) else ''
        f_+=f'rotate({num(r)}deg)' if round(r,1) else ''
        body+=f'{num(p,2)}%{{transform:{f_ or "none"}}}'
    css.append(f'@keyframes {n}{{{body}}}.{n}{{animation-name:{n}}}')
print('keyframes',tot)

A=lambda n,inner,x=0,y=0:f'<g transform="translate({x:.1f} {y:.1f})"><g class="a {n}">{inner}</g></g>'
def spine_svg(i):
    main={0:'M284 293q0-12 12-7l119 74q8 5 8 16v45H284zM284 428h139v13H284zM284 447h139v202H284zM284 655h139v13H284zM284 674h139v65H284z',1:'',2:'M740 293q0-12-12-7l-119 74q-8 5-8 16v45h139zM601 428h139v13H601zM601 447h139v202H601zM601 655h139v13H601zM601 674h139v65H601z'}[i]
    lite={0:'M300 280l32-8q5-1 9 2l118 78q-14 10-29 8z',1:'M464 370q48 38 96 0v80h-96zM464 457h96v13h-96zM464 476h96v191h-96zM464 674h96v13h-96zM464 693h96v46h-96z',2:'M724 280l-32-8q-5-1-9 2l-116 78q14 10 29 8z'}[i]
    foot={0:284,1:512,2:740}[i]           # the corner it rocks on
    return A(f'b{i}',f'<g transform="scale({bs}) translate({-foot} -739)"><path fill="#E8A82C" d="{main}"/><path fill="#FCD283" d="{lite}"/></g>',bx+(foot-512)*bs,XT)
fx=f'translate({foxx-477*fs:.1f} {XT-470*fs:.1f}) scale({fs})'
word_svg=''.join(A(f'l{i}',f'<path d="{d}"/>',LX[i],BASE) for i,d in enumerate(letters))
def crumb(i,c):
    k=c['k']; q=[(k*random.uniform(.75,1.1)*math.cos(a*1.257),k*random.uniform(.75,1.1)*math.sin(a*1.257)) for a in range(5)]
    return f'<path class="a c{i} off" d="M{"L".join(f"{x:.1f} {y:.1f}" for x,y in q)}Z"/>'
svg=f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t">
<title id="t">kitsupanic</title>
<style>.a{{animation:{T}s linear 1 backwards}}.off{{transform:translate(0,600px)}}{''.join(css)}@media (prefers-reduced-motion:reduce){{.a{{animation:none}}}}</style>
<defs><clipPath id="c"><rect width="{W}" height="{H}" rx="16"/></clipPath><clipPath id="l"><path d="M0 0H{W}V{XT+2:.1f}H0Z"/></clipPath><clipPath id="p"><path d="M0 0H{W}V{XT+17:.1f}H0Z"/></clipPath></defs>
<g clip-path="url(#c)">
<rect width="{W}" height="{H}" fill="#14110a"/>
<g clip-path="url(#l)"><g class="a fox"><g transform="{fx}">{fox}</g></g></g>
<g fill="#f6eee1">{word_svg}</g>
<g clip-path="url(#p)" fill="none"><g class="a pawl"><g transform="{fx}">{paw(180)}</g></g><g class="a pawr"><g transform="{fx}">{paw(661)}</g></g></g>
{spine_svg(0)}{spine_svg(1)}{spine_svg(2)}
<g fill="#d9b98a">{''.join(crumb(i,c) for i,c in enumerate(crumbs))}</g>
{A('spirit',spirit,SX,XT-10)}
<g transform="translate({hx:.1f} {hy:.1f})"><g class="a hook"><g transform="scale({hs}) translate(-358 0)">
<g transform="translate(355 355)"><g class="a tag"><g transform="translate(-355 -355)"><path d="M358 360C330 370 290 398 270 366C258 344 258 292 264 250" stroke-width="30" fill="none" stroke="#efe7da" stroke-linecap="round"/><path d="M262 208L280 258L294 290L268 272L249 258Z" fill="#efe7da" stroke="#efe7da" stroke-width="8" stroke-linejoin="round"/></g><g transform="rotate(-18)"><path d="M-45-62H45L107 20V293H-107V20ZM36 0A36 36 0 1 0-36 0A36 36 0 1 0 36 0Z" fill="#ff8a3d" fill-rule="evenodd" stroke="#ff8a3d" stroke-width="12" stroke-linejoin="round"/><path d="M-98 233H98" stroke="#16120d" stroke-width="9" stroke-linecap="round" stroke-dasharray="16 18"/></g></g></g>
<g fill="none" stroke="#efe7da" stroke-linecap="round" stroke-linejoin="round"><path d="M358-2400V94" stroke-width="26"/><circle cx="358" cy="133" r="34" stroke-width="28"/><path d="M354 168C348 196 336 216 340 234C346 252 398 268 402 302C405 330 386 350 358 360" stroke-width="30"/></g>
</g></g></g>
</g></svg>"""
Path(__file__).with_name('banner.svg').write_text(svg); print(len(svg))
