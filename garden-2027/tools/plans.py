#!/usr/bin/env python3
"""Top-view garden plans at 1:125 on A3, from data/home.json. Units m; u right, v down (towards the garden).

What stands in the garden today is read from data/home.json; only the designs (D) live here."""
import json,math,os,random,html,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import sun as SUN
S=SUN.S; OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../plans'); K=8.0; U0,V0=-6.89,-7.28; MX,MY=8,8
C=dict(lawn='#cfdfb0',meadow='#dde0a0',planting='#b9c79a',bark='#c9b49c',gravel='#e6dfd1',deck='#d2a878',paving='#d3d1cc',slate='#a9adb0',shade='#8fae93',house='#f4f2ee',ink='#26312b')
def inpoly(p,x,y):
    c=False
    for i in range(len(p)):
        (a,b),(e,f)=p[i-1],p[i]
        if (b>y)!=(f>y) and x<(e-a)*(y-b)/(f-b)+a: c=not c
    return c
class Poly:
    def __init__(s,k,p,**o): s.k,s.p,s.o=k,p,o
    def has(s,x,y): return inpoly(s.p,x,y)
    def svg(s,**a): return '<polygon points="%s" %s/>'%(' '.join('%.3f,%.3f'%tuple(q) for q in s.p),at(a))
class Circ:
    def __init__(s,k,x,y,r,**o): s.k,s.x,s.y,s.r,s.o=k,x,y,r,o
    def has(s,x,y): return math.hypot(x-s.x,y-s.y)<s.r
    def svg(s,**a): return f'<circle cx="{s.x}" cy="{s.y}" r="{s.r}" {at(a)}/>'
class Way:
    """smooth strip of width w along points"""
    def __init__(s,k,p,w,**o):
        s.k,s.w,s.o=k,w,o; q=[p[0]]+p+[p[-1]]; s.l=[]
        for i in range(1,len(q)-2):
            for t in [j/10 for j in range(10)]:
                s.l.append(tuple(.5*(2*q[i][d]+(q[i+1][d]-q[i-1][d])*t+(2*q[i-1][d]-5*q[i][d]+4*q[i+1][d]-q[i+2][d])*t*t+(3*q[i][d]-q[i-1][d]-3*q[i+1][d]+q[i+2][d])*t**3) for d in(0,1)))
        s.l.append(tuple(p[-1]))
    def has(s,x,y): return any(SUN.seg((x,y),a,b)<s.w/2 for a,b in zip(s.l,s.l[1:]))
    def svg(s,**a):
        f=a.pop('fill'); st=a.pop('stroke',None); sw=a.pop('stroke_width',0)
        d=' '.join('%.3f,%.3f'%q for q in s.l); r=''
        if st: r+=f'<polyline points="{d}" fill="none" stroke="{st}" stroke-width="{s.w+2*sw}"/>'
        return r+f'<polyline points="{d}" fill="none" stroke="{f}" stroke-width="{s.w}"/>'
def at(a): return ' '.join('%s="%s"'%(k.replace('_','-'),v) for k,v in a.items())
def rect(k,x0,y0,x1,y1,**o): return Poly(k,[(x0,y0),(x1,y0),(x1,y1),(x0,y1)],**o)
# --- existing site
PLOT=S['plot']['polygon']; HEDGE=PLOT[2:]   # the whole garden boundary, from the fence corner round to the driveway
by=lambda key,id: next(x for x in S[key] if x['id']==id)
area=lambda k,id: Poly(k,by('areas',id)['polygon'])
HOUSE=[(0,0),(16.64,0),(16.64,8.31),(14.7,8.31),(12.79,8.31),(12.79,11.67),(6.64,11.67),(6.64,8.31),(0,8.31)]
PAV=[Poly('paving',a['polygon']) for a in S['areas'] if a['kind'] in('paving','deck')]
STONE=area('slate','stone-strip')
def line_at(s):                       # point and inward normal at distance s from the fence corner along the garden boundary
    for a,b in zip(HEDGE,HEDGE[1:]):
        L=math.hypot(b[0]-a[0],b[1]-a[1])
        if s<=L: t=s/L; dx,dy=(b[0]-a[0])/L,(b[1]-a[1])/L; return a[0]+dx*s,a[1]+dy*s,-dy*-1,dx*1
        s-=L
    return None
def total(): return sum(math.dist(a,b) for a,b in zip(HEDGE,HEDGE[1:]))
def strip(s0,s1,w0,wf,step=.4):
    o,i=[],[]; s=s0
    while s<=s1+1e-6:
        q=line_at(s)
        if not q: break
        x,y,nx,ny=q
        if y<1.5 and x<-5: break
        if not SUN_IN(x+nx*.3,y+ny*.3): nx,ny=-nx,-ny
        o.append((x+nx*w0,y+ny*w0)); w=wf(x,y,s); i.append((x+nx*w,y+ny*w)); s+=step
    return o+i[::-1]
SUN_IN=lambda x,y: inpoly(PLOT,x,y)
SHED=by('fences','shed-wall')['points']; WALL_END=math.dist(HEDGE[0],SHED[1])   # neighbour's shed wall
S_WEST=next(s/10 for s in range(0,900) if line_at(s/10) and line_at(s/10)[0]<-3.9)
# lawn edge of the bark bed: the line the user drew, smoothed
EDGE=Way('',[tuple(q) for q in by('areas','bark-bed')['lawnEdge']],1).l
def westbed(vend):                    # plantable strip between the hedge (0.9 m deep) and the traced edge, down to v = vend
    o=[];s=S_WEST-6
    while line_at(s) and not(line_at(s)[1]<1.6 and line_at(s)[0]<-5):
        x,y,nx,ny=line_at(s)
        if not SUN_IN(x+nx*.3,y+ny*.3): nx,ny=-nx,-ny
        if y+ny*.9<=vend and x<2: o.append((x+nx*.9,y+ny*.9))
        s+=.4
    return Poly('planting',o+[p for p in EDGE if p[1]<=vend and p[0]<2])
BED=area('bark','bark-bed')
# dark strip beside the gable, max 1 h of sun a day in summer (user, 2026-12-24): v up to 9.2
SHADE=Poly('shade',[(-6.0,1.45),(-1.2,1.45),(-1.2,8.91),(-1.05,9.3),(-5.7,9.3)])
STEPS=[rect('paving',-3.35+.28*math.sin(i*1.1),1.7+i*.74,-2.8+.28*math.sin(i*1.1),2.15+i*.74,step=1) for i in range(10)]
BED_WALL,SLATE_NW=area('slate','slate-shed'),area('slate','slate-north-west')
crown=lambda p:(p['x'],p['y'],p['d']/2)
WEEP,CONIF=([crown(p) for p in S['plants'] if p.get('species')==k] for k in('weeping','conifer'))
FRUIT={p['id']:p['species'].capitalize() for p in S['plants'] if p.get('planted')}
YOUNG=[(p['x'],p['y'],p['ring']/2) for p in S['plants'] if p['id'] in FRUIT]
BOX=[(p['id'],p['x'],p['y'],p['d']/2) for p in S['plants'] if 'Box' in p['name']]
HAZEL,OLD=(crown(by('plants',i)) for i in('tree-twisted','tree-apple'))
# beds: name, centre u, v, size u, size v
BEDS0=[(n,*(by('planters',i)[k] for k in('x','y','w','d'))) for n,i in(('Herbs','bed-low'),('Strawb.','bed-cloche-1'),('Strawb.','bed-cloche-2'),('Vegetables','bed-long'),('Berries','box-black'))]
COMPOST=tuple(by('planters','compost-bin')[k] for k in('x','y'))
BEDSN=[('Herbs',28.65,2.1,.8,1.2),('Strawb.',28.65,3.7,.8,1.2),('Strawb.',28.65,5.3,.8,1.2),('Berries',28.65,6.9,.8,1.2),('Vegetables',26.85,4.2,1.0,3.8)]
D={}
D['today']=dict(t='Today',sub='The garden as it is, to check the base',soft=[],hard=[],beds=BEDS0,compost=COMPOST,box=[b[0] for b in BOX],
  lab=[(4,20,'Lawn'),(22,11,'Lawn'),(-4.95,7.4,'Bark bed',-90),(-2.8,5.4,'Max 1 h of sun'),(24.6,16.4,'Shed wall',-31)],
  text=['Check these; they are read from photos, not measured:','• the long bed (drawn 1.0 x 3.8 m) and berry box position','• compost bin, conifers and shed wall','• depth of the bark bed: its edge follows your red line','• trunks of the hazel, old apple and weeping trees','','Taped: bed group 2.7 x 4.8 m, small beds 1.2 x 0.8 m.','Taped or from the house model: house, garage, east','fence, garden gate and paving at the gate.','Plot outline from an aerial photo: ±0.25 m or so.'])
D['a']=dict(t='A  Lounge by the conifers',sub='Most lawn, smallest change',
  soft=[westbed(22),SHADE,rect('planting',10.0,17.2,11.6,21.0),rect('planting',11.6,20.4,15.6,21.0),rect('planting',15.6,17.2,17.2,20.4)],
  hard=STEPS+[rect('deck',11.6,17.2,15.6,20.4,name='Lounge deck',size='4.0 x 3.2 m',dx=1.7),Circ('gravel',4.2,20.0,1.5,name='Fire',size='ø 3.0 m')]
       +[rect('paving',13.3,14.95+i*.76,13.9,15.35+i*.76,step=1) for i in range(3)],
  fire=(4.2,20.0),seat=(13.6,18.8),beds=BEDS0,compost=(28.5,7.2),box=['shrub-w','shrub-e','box-strip-1','box-strip-2','box-strip-3'],furn='sofa',
  lab=[(3.6,14.6,'Lawn'),(22,11,'Lawn'),(-3.1,9.05,'Shade garden')],
  text=['New','• Low timber deck with a lounge corner, straight out','  from the covered terrace','• Gravel circle with a fire bowl on the open lawn','• Flower borders on both sides of the deck, and in','  the bark bed beside the fruit trees','• Shade garden instead of grass beside the gable','','Moves','• Compost bin, to the vegetable beds','','Stays','• Everything else, including all box shrubs'])
D['b']=dict(t='B  Two garden rooms',sub='Lounge and fire on one axis, with a border between',
  soft=[Poly('meadow',[(-7,10.6),(.6,10.6),(1.3,12.5),(1.2,15),(.9,17.5),(1.4,20),(2.2,22.4),(4.2,23.6),(4.8,29),(-7,29)]),westbed(15),SHADE,
        rect('planting',7.0,15.9,9.2,18.7),rect('planting',7.0,20.3,9.2,23.6),Poly('planting',strip(.3,9.9,0,lambda x,y,s:2.2)),rect('planting',10.6,20.2,15.0,21.0)],
  hard=STEPS+[Way('gravel',[(10.0,15.0),(10.0,17.0),(10.0,20.1)],1.2),Way('gravel',[(10.6,19.5),(8,19.5),(5,19.5)],1.2),Circ('gravel',4.2,19.5,2.2,name='Fire',size='ø 4.4 m'),
        rect('deck',10.6,16.8,15.0,20.2,name='Deck + pergola',size='4.4 x 3.4 m'),rect('gravel',25.4,1.3,29.05,8.1)],
  fire=(4.2,19.5),seat=(12.8,18.5),beds=BEDSN,compost=(26.85,7.1),box=['shrub-w','shrub-e','box-strip-1','box-strip-2'],furn='pergola',
  lab=[(4.2,12.6,'Lawn'),(21.5,11,'Lawn'),(-2.4,20.6,'Long grass, bulbs'),(-3.1,9.05,'Shade garden'),(8.1,17.35,'Border',-90),(24.4,15.9,'Border',-31)],
  text=['New','• Deck with a light pergola over half of it','• Larger fire circle with two curved benches','• Tall border of grasses and flowers between them','• Gravel paths, 1.2 m wide','• Long grass with bulbs around the fruit trees,','  cut twice a year','• Border in front of the shed wall','• Shade garden instead of grass beside the gable','','Moves','• Vegetable beds, in line on gravel','• Compost bin, beside them','','Removed','• One box shrub, by the old apple tree','','Stays','• The growing space, 7.6 m²'])
D['c']=dict(t='C  Garden walk',sub='Least lawn, most flowers, a loop to stroll',
  soft=[Poly('meadow',[(-7,10.4),(2,10.4),(2,18),(3.6,20),(5,22),(5,29),(-7,29)]),Poly('meadow',[(20.6,4.6),(21.6,3.2),(25.0,2.8),(25.0,10),(29.05,9.0),(29.05,14.3),(16,24),(15.8,17),(19.9,13.0)]),
        Way('planting',[(2.2,10.0),(1.9,13.0),(2.0,16.0),(2.9,18.6)],4.0),Way('planting',[(5.6,21.9),(8.5,21.9),(11.0,21.6)],2.6),
        Way('planting',[(15.8,18.9),(18.4,16.2),(20.6,13.1),(23.2,9.6),(24.6,7.4)],4.6),westbed(22),SHADE,Poly('planting',strip(.3,9.9,0,lambda x,y,s:2.0)),
        Poly('lawn',[(2.6,9.4),(6.6,9.4),(6.6,15.0),(11.4,15.0),(11.4,19.0),(8.4,19.9),(5.0,19.6),(3.5,17.6),(2.6,15.8)]),rect('planting',11.4,20.6,15.8,21.2)],
  hard=STEPS+[Way('gravel',[(2.2,9.5),(1.9,13.0),(2.0,16.0),(3.0,18.8)],1.2),Way('gravel',[(4.2,20.2),(8.0,20.5),(11.6,19.8)],1.2),Way('gravel',[(13.6,14.3),(13.6,16.0),(13.6,17.1)],1.2),
        Way('gravel',[(15.7,18.8),(18.4,16.2),(20.6,13.1),(23.2,9.6),(25.3,7.2)],1.2),Circ('gravel',4.0,20.2,2.0,name='Fire',size='ø 4.0 m'),
        rect('gravel',11.4,17.0,15.8,20.6,name='Gravel lounge',size='4.4 x 3.6 m'),rect('gravel',24.8,1.3,29.05,8.1)],
  fire=(4.0,20.2),seat=(13.6,18.8),beds=BEDSN,compost=(26.85,7.1),box=['box-strip-1','box-strip-2'],furn='bench',
  lab=[(5.3,16.6,'Lawn'),(-2.2,20.6,'Long grass, bulbs'),(25.6,13.4,'Flower meadow'),(-3.1,9.05,'Shade garden')],
  text=['New','• Gravel lounge with a built-in L-shaped bench','• Loop of gravel paths, 1.2 m wide: patio, fire,','  lounge, kitchen garden','• Drifts of grasses and perennials along the paths','• Flower meadow around the hazel, cut once or twice','  a year','• Fire circle as a stop on the way','• Shade garden instead of grass beside the gable','','Moves','• Vegetable beds and compost, into a small kitchen','  garden on gravel','','Removed','• Two box shrubs by the living room window and','  one by the old apple tree','','Stays','• The growing space, 7.6 m²'])
BATH={'a':(8.5,17.6),'b':(18.6,14.7),'c':(8.3,16.3)}
BEE=(-2.1,14.1); SAND=(-1.9,18.7); FEED=by('plants','tree-apple')['feeder']; NEST=[(25.9,16.55),(19.7,19.0)]
EXTRA={'a':['• Clover and self-heal in the lawn by the fruit trees'],'b':[],'c':[]}
for k in 'abc':
    t=D[k]['text']; i=t.index('Moves')
    t[i:i]=['Bees and birds','• Bee hotel on a post, facing south, and 1 m² of bare','  sand, both by the fruit trees']+EXTRA[k]+['• Bird bath in the open, seen from the house','• Two nest boxes; the feeder stays in the apple tree','']
# plan B with a gravel lounge and built-in bench as in plan C, under the pergola, instead of the timber deck
_swap={'• Deck with a light pergola over half of it':['• Gravel lounge with a built-in L-shaped bench, as in C','• Light pergola over the bench corner and the table']}
D['b-plus']=dict(D['b'],t='B+  Garden rooms, gravel lounge',sub='Plan B, with the bench lounge from C under the pergola',style='b',furn='bench',
  text=[u for t in D['b']['text'] for u in _swap.get(t,[t])],
  # the two tall borders reach the paths here: B leaves 20 cm of lawn between them, too narrow to mow
  soft=[l for l in D['b']['soft'] if not(isinstance(l,Poly) and l.p[0] in((10.6,20.2),(7.0,15.9),(7.0,20.3)))]+[rect('planting',7.0,15.9,9.4,18.9),rect('planting',7.0,20.1,9.2,23.6),rect('planting',10.6,20.4,15.0,21.2)],
  hard=[h for h in D['b']['hard'] if h.k!='deck']+[rect('gravel',10.6,16.8,15.0,20.4,name='Lounge + pergola',size='4.4 x 3.6 m')],
  bench=(10.7,17.9,14.4,20.3),pergola=(10.75,16.95,13.35,20.25))
D['c']['bench']=(11.5,17.4,15.2,20.5)      # outer corners of the L: west side and south side, .5 deep
def classify(d,step=.1):
    layers=[l for l in d['soft'] if l.k=='meadow']+[BED]+[l for l in d['soft'] if l.k!='meadow']+[BED_WALL if d is D['today'] or d is D['a'] else Poly('x',[(0,0)]*3),STONE,SLATE_NW]+d['hard']+PAV+[Poly('house',HOUSE)]
    A={};G={}; n=0
    for j in range(int(28.1/step)):
        for i in range(int(37/step)):
            x,y=U0+(i+.5)*step,(j+.5)*step
            if not inpoly(PLOT,x,y): continue
            k='lawn'
            for l in layers:
                if l.has(x,y): k=l.k
            A[k]=A.get(k,0)+step*step; G[i,j]=k
    return A,G
HATCH='''<defs>
<pattern id="pv" width=".4" height=".28" patternUnits="userSpaceOnUse"><rect width=".4" height=".28" fill="#d3d1cc"/><path d="M0 0H.4M0 .14H.4M.1 0V.14M.3 .14V.28" stroke="#bdbab3" stroke-width=".014"/></pattern>
<pattern id="dk" width=".145" height="1" patternUnits="userSpaceOnUse"><rect width=".145" height="1" fill="#d2a878"/><path d="M0 0V1" stroke="#a87f52" stroke-width=".018"/></pattern>
<pattern id="gv" width=".5" height=".5" patternUnits="userSpaceOnUse"><rect width=".5" height=".5" fill="#e8e1d3"/><g fill="#c9bfab"><circle cx=".08" cy=".1" r=".022"/><circle cx=".3" cy=".05" r=".018"/><circle cx=".42" cy=".25" r=".022"/><circle cx=".17" cy=".32" r=".018"/><circle cx=".33" cy=".42" r=".022"/></g></pattern>
<pattern id="sl" width=".4" height=".4" patternUnits="userSpaceOnUse"><rect width=".4" height=".4" fill="#b4b7b9"/><g fill="#8b9094"><circle cx=".08" cy=".1" r=".03"/><circle cx=".28" cy=".06" r=".025"/><circle cx=".2" cy=".27" r=".03"/><circle cx=".36" cy=".32" r=".022"/></g></pattern></defs>'''
FILL=dict(gravel='url(#gv)',deck='url(#dk)',paving='url(#pv)',slate='url(#sl)',bark=C['bark'],shade=C['shade'],planting=C['planting'],meadow=C['meadow'],lawn=C['lawn'])
def sunline(p):
    f=lambda dec,eot:[(h/4,SUN.lit(p,*SUN.sun(dec,eot,h/4))) for h in range(40,87) if SUN.sun(dec,eot,h/4)[0]>.035]
    t=lambda h:'%d:%02d'%(int(h),h%1*60); r=dict(f(23.4,-2)); m=[l for h,l in r.items() if 12<=h<15]
    e=max(h for h,l in r.items() if l)+.25; b=e-.25
    while r.get(b-.25): b-=.25
    return ['12:00 to 15:00: shade %d%% of the time'%(5*round(100*m.count(False)/len(m)/5)),f'Evening: sun from {t(b)} to {t(e)}']
def draw(key):
    d=D[key]; name=key; A,G=classify(d); rnd=random.Random(7); o=[]; W=o.append; new=key!='today'; key=d.get('style',key)
    W(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 297" width="420mm" height="297mm" font-family="Segoe UI, Helvetica, Arial, sans-serif" fill="{C["ink"]}">{HATCH}<rect width="420" height="297" fill="#fffefb"/>')
    W(f'<g transform="translate({MX-U0*K},{MY-V0*K}) scale({K})">')
    W(Poly('',PLOT).svg(fill=C['lawn']))
    W('<clipPath id="pl">'+Poly('',PLOT).svg()+'</clipPath><g clip-path="url(#pl)">')
    steel=dict(stroke='#9a5a3a',stroke_width=.05)
    for l in [l for l in d['soft'] if l.k=='meadow']: W(l.svg(fill=FILL['meadow'],stroke=FILL['meadow'],stroke_width=.6,stroke_linejoin='round'))
    for l in [BED]: W(l.svg(fill=FILL['bark'],**steel))
    for l in [l for l in d['soft'] if l.k!='meadow']: W(l.svg(fill=FILL[l.k],**(steel if l.k in('planting','shade') and isinstance(l,Poly) else {})))
    if key in('today','a'): W(BED_WALL.svg(fill=FILL['slate']))
    for l in(STONE,SLATE_NW): W(l.svg(fill=FILL['slate']))
    # plants, only where the final surface is planting or meadow
    pal={'a':['#7d9560','#93a86f','#a58fb8','#c9b36a','#e8e4da'],'b':['#7d9560','#a3ad6c','#8f7fb0','#cdb46b','#f0ece2','#b56f7a'],'c':['#7d9560','#a3ad6c','#8f7fb0','#cdb46b','#f0ece2','#c07f88']}.get(key,['#8fa06f'])
    dots=[]
    for (i,j),k in G.items():
        x,y=U0+(i+.5)*.1,(j+.5)*.1
        if k=='planting' and rnd.random()<.055: dots.append((x,y,rnd.uniform(.14,.32),pal[int((math.sin(x*.9+1.3*math.sin(y*.7))+1)/2*(len(pal)-.01)) if rnd.random()<.7 else rnd.randrange(len(pal))]))
        if k=='shade' and rnd.random()<.05: dots.append((x,y,rnd.uniform(.16,.34),rnd.choice(['#4f7a5a','#5f8a62','#77a07a','#a9c29a','#e9efe6','#9db7cf'])))
        if k=='meadow' and rnd.random()<.05: dots.append((x,y,rnd.uniform(.03,.07),rnd.choice(['#a9ad5f','#a9ad5f','#fdfcf4','#8f7fb0','#d9a83f'])))
    for x,y,r,c in dots: W(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" fill="{c}" fill-opacity=".9"/>')
    W('</g>')
    for l in [h for h in d['hard'] if isinstance(h,Way)]: W(l.svg(fill='#e8e1d3',stroke='#9a5a3a',stroke_width=.04))
    for l in [h for h in d['hard'] if isinstance(h,Way)]: W(l.svg(fill='url(#gv)'))
    for l in [h for h in d['hard'] if not isinstance(h,Way)]: W(l.svg(fill=FILL[l.k],stroke='#9a5a3a' if l.k=='gravel' else '#8a6a48' if l.k=='deck' else '#a9a69f',stroke_width=.04))
    W(rect('',16.1,-1.6,16.7,.02).svg(fill=FILL['paving']))
    for l in PAV: W(l.svg(fill=FILL['paving'],stroke='#a9a69f',stroke_width=.05))
    # hedges
    def blobs(pts,w,inside,col):
        for a,b in zip(pts,pts[1:]):
            L=math.dist(a,b); n=max(1,int(L/.55))
            for i in range(n):
                t=(i+rnd.random()*.5)/n; x,y=a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t
                W(f'<circle cx="{x+inside[0]*.4:.2f}" cy="{y+inside[1]*.4:.2f}" r="{rnd.uniform(.42,.6):.2f}" fill="{rnd.choice(col)}" stroke="#4d6243" stroke-width=".02"/>')
    s=WALL_END+.7
    while True:
        q=line_at(s)
        if not q or (q[1]<1.2 and q[0]<-5): break
        x,y,nx,ny=q
        if not SUN_IN(x+nx*.3,y+ny*.3): nx,ny=-nx,-ny
        W(f'<circle cx="{x+nx*.45:.2f}" cy="{y+ny*.45:.2f}" r="{rnd.uniform(.42,.62):.2f}" fill="{rnd.choice(["#7b9168","#879b6f","#6f8560"])}" stroke="#4d6243" stroke-width=".02"/>'); s+=.62
    for f in S['fences']:
        if f['id'] in('hedge-north','hedge-driveway'): blobs(f['points'],1,(0,1),['#6f8560','#66805a'])
    a,b=SHED; W(f'<line x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}" stroke="#5b3a2e" stroke-width=".22"/>')
    f=[f for f in S['fences'] if f['id']=='fence-east'][0]['points']; W(f'<line x1="{f[0][0]}" y1="{f[0][1]}" x2="{f[1][0]}" y2="{f[1][1]}" stroke="#8d7a5c" stroke-width=".14"/>')
    # buildings
    W(Poly('',HOUSE).svg(fill=C['house'],stroke='#3a423d',stroke_width=.12)); W(rect('',16.44,-7.17,26.45,-1.52).svg(fill=C['house'],stroke='#3a423d',stroke_width=.12))
    W('<path d="M12.79 11.67H16.64V8.31" fill="none" stroke="#3a423d" stroke-width=".05" stroke-dasharray=".25 .15"/>')
    # furniture on new places
    bx=lambda x,y,w,h,c='#faf7f0',r=.06:W(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}" stroke="#6b6458" stroke-width=".03"/>')
    if d.get('furn')=='sofa': bx(12.0,19.3,2.6,.8);bx(12.0,17.6,.8,1.65);bx(13.2,18.05,1.1,.7,'#c8a57a')
    if d.get('furn')=='pergola':
        bx(11.0,19.1,2.6,.8);bx(11.0,17.3,.8,1.75);bx(12.2,17.8,1.1,.7,'#c8a57a')
        for i in range(8): W(f'<line x1="{10.7+i*.36:.2f}" y1="16.8" x2="{10.7+i*.36:.2f}" y2="20.2" stroke="#5a4a38" stroke-width=".07" stroke-opacity=".75"/>')
        W('<rect x="10.65" y="16.85" width="2.6" height="3.3" fill="none" stroke="#5a4a38" stroke-width=".12"/>')
    if d.get('furn')=='bench':
        x0,y0,x1,y1=d['bench']; q=f'M{x0+.25:.2f} {y0}V{y1-.25:.2f}H{x1}'
        W(f'<path d="{q}" fill="none" stroke="#6b5136" stroke-width=".56"/><path d="{q}" fill="none" stroke="#d2a878" stroke-width=".5"/>');bx(round(x0+1.2,2),round(y1-2.1,2),1.2,.8,'#c8a57a')
    if d.get('pergola'):
        x0,y0,x1,y1=d['pergola']
        for i in range(8): W(f'<line x1="{x0+.05+i*(x1-x0-.1)/7:.2f}" y1="{y0}" x2="{x0+.05+i*(x1-x0-.1)/7:.2f}" y2="{y1}" stroke="#5a4a38" stroke-width=".07" stroke-opacity=".75"/>')
        W(f'<rect x="{x0}" y="{y0}" width="{x1-x0:.2f}" height="{y1-y0:.2f}" fill="none" stroke="#5a4a38" stroke-width=".12"/>')
    if d.get('fire'):
        x,y=d['fire']; r={'a':1.05,'b':1.6,'c':1.5}[key]
        if key!='a':
            for a0 in(-150,30):
                p=[(x+r*math.cos(math.radians(a0+t)),y+r*math.sin(math.radians(a0+t))) for t in range(0,121,10)] if key=='c' else [(x+r*math.cos(math.radians((60 if a0>0 else -120)+t-(0))),y+r*math.sin(math.radians((60 if a0>0 else -120)+t))) for t in range(0,(101 if a0>0 else 71),10)]
                W('<polyline points="%s" fill="none" stroke="#a87f52" stroke-width=".42"/>'%' '.join('%.2f,%.2f'%q for q in p))
        else:
            for t in(20,110,200,290): bx(round(x+r*math.cos(math.radians(t))-.25,2),round(y+r*math.sin(math.radians(t))-.25,2),.5,.5)
        W(f'<circle cx="{x}" cy="{y}" r=".4" fill="#3b3b3b"/><circle cx="{x}" cy="{y}" r=".24" fill="#e08a3c"/>')
    for n,x,y,w,h in d['beds']:
        W(f'<rect x="{x-w/2:.2f}" y="{y-h/2:.2f}" width="{w}" height="{h}" fill="#7f9a57" stroke="#8a6238" stroke-width=".08"/>')
    cx,cy=d['compost']; W(f'<rect x="{cx-.4}" y="{cy-.4}" width=".8" height=".8" fill="#3c4347"/>')
    for i,x,y,r in BOX:
        if i in d['box']: W(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#5f7d4c" stroke="#3f5735" stroke-width=".04"/>')
        elif new: W(f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="#a04a3a" stroke-width=".05" stroke-dasharray=".15 .12"/>')
    for x,y,r in CONIF: W(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#4d6b4a" fill-opacity=".72" stroke="#2f4a30" stroke-width=".05"/><circle cx="{x}" cy="{y}" r=".16" fill="#4a3625"/>')
    for x,y,r in(HAZEL,OLD): W(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#8aa66a" fill-opacity=".55" stroke="#4d6b3a" stroke-width=".05"/><circle cx="{x}" cy="{y}" r=".16" fill="#4a3625"/>')
    for x,y,r in WEEP: W(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#a58f6c" fill-opacity=".5" stroke="#6b5a3a" stroke-width=".05"/><circle cx="{x}" cy="{y}" r=".1" fill="#4a3625"/>')
    for x,y,r in [(x,y,max(r,.5) if key in('b','c') else r) for x,y,r in YOUNG]: W(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#b08c68"/><circle cx="{x}" cy="{y}" r=".62" fill="#8aa66a" fill-opacity=".5" stroke="#4d6b3a" stroke-width=".04"/><circle cx="{x}" cy="{y}" r=".07" fill="#4a3625"/>')
    fx,fy=FEED; W(f'<circle cx="{fx}" cy="{fy}" r=".2" fill="#1f6b4f" stroke="#fff" stroke-width=".05"/>')
    if new:
        x,y=BATH[key]; W(f'<circle cx="{x}" cy="{y}" r=".42" fill="#d9d5cb" stroke="#7d7a72" stroke-width=".05"/><circle cx="{x}" cy="{y}" r=".3" fill="#8fc0d6"/>')
        x,y=SAND; W(f'<ellipse cx="{x}" cy="{y}" rx=".68" ry=".47" fill="#ecd9a4" stroke="#b59a5a" stroke-width=".05"/>')
        x,y=BEE; W(f'<rect x="{x-.3}" y="{y-.15}" width=".6" height=".3" fill="#d99a2b" stroke="#6b4a1c" stroke-width=".06"/>')
        for x,y in NEST: W(f'<rect x="{x-.17}" y="{y-.17}" width=".34" height=".34" fill="#7a4f8a" stroke="#fff" stroke-width=".05"/>')
    W('</g>')
    P=lambda u,v:(MX+(u-U0)*K,MY+(v-V0)*K)
    def T(x,y,s,sz=2.7,anc='middle',w=400,rot=0,halo=True,col=None):
        h='paint-order="stroke" stroke="#fffefb" stroke-width=".9" stroke-linejoin="round" ' if halo else ''
        W(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{sz}" text-anchor="{anc}" font-weight="{w}" {h}'+(f'transform="rotate({rot} {x:.2f} {y:.2f})" ' if rot else '')+(f'fill="{col}" ' if col else '')+f'>{html.escape(s)}</text>')
    L=lambda u,v,s,**k:T(*P(u,v),s,**k)
    L(3.6,4.4,'House',sz=4,w=600);L(21.4,-4.2,'Garage and office',sz=3.2,w=600);L(4.5,-3.2,'Driveway',sz=3);L(22,-.1,'Yard');L(10,13.6,'Patio');L(14.5,10.2,'Covered terrace',sz=2.4);L(27.75,-4.2,'Bikes',sz=2.4)
    L(HAZEL[0],HAZEL[1]+.75,'Corkscrew hazel',sz=2.4);L(OLD[0]-.2,OLD[1]+.8,'Old apple tree',sz=2.4);L(17.4,23.95,'Conifers',sz=2.6,rot=-31)
    for x,y,_ in WEEP: L(x,y+.5,'Weeping tree',sz=2)
    for p in S['plants']:
        if p['id'] in FRUIT: L(p['x']+.75,p['y']+.12,FRUIT[p['id']],sz=2.2,anc='start')
    L(FEED[0]-.3,FEED[1]+.08,'Feeder',sz=2,anc='end')
    if new:
        L(BATH[key][0],BATH[key][1]+.8,'Bird bath',sz=2.2); L(SAND[0],SAND[1]+.85,'Sand for bees',sz=2.2); L(BEE[0],BEE[1]+.5,'Bee hotel',sz=2.2)
        L(NEST[0][0]-.3,NEST[0][1]-.15,'Nest box',sz=2,anc='end'); L(NEST[1][0]-.3,NEST[1][1]+.05,'Nest box',sz=2,anc='end')
    for q in d['lab']: L(q[0],q[1],q[2],rot=q[3] if len(q)>3 else 0)
    if key!='today' : pass
    for n,x,y,w,h in d['beds']: L(x+.0,y+.1,n,sz=1.75 if n!='Vegetables' else 2,rot=-90 if h>w else 0)
    L(cx,cy+.72,'Compost',sz=2) if key=='a' else L(cx-.55,cy+.1,'Compost',sz=2,anc='end')
    for h in d['hard']:
        n=h.o.get('name')
        if not n: continue
        if n=='Fire': o_=(h.r+.5) if key=='c' else (-h.r-.55); L(h.x,h.y+o_,'Fire circle',w=600);L(h.x,h.y+o_+.35,h.o['size'],sz=2.3)
        else: dx=h.o.get('dx',.2); L(h.p[2][0]+dx,h.p[0][1]+.45,n,w=600,anc='start');L(h.p[2][0]+dx,h.p[0][1]+.85,h.o['size'],sz=2.3,anc='start')
    # panel
    X=314; y=20; T(X,y,d['t'],6,'start',700,halo=False); y+=6; T(X,y,d['sub'],3.1,'start',halo=False,col='#5b655e'); y+=10
    for t in d['text']:
        if t: T(X+(2.2 if t[0]==' ' else 0),y,t.strip(),3.0,'start',700 if t in('Bees and birds','New','Moves','Stays','Removed') else 400,halo=False)
        y+=4.6 if t else 2.6
    y+=4; T(X,y,'Areas',3.0,'start',700,halo=False); y+=5
    names=[('lawn','Mown lawn'),('meadow','Long grass and meadow'),('planting','Flower planting'),('shade','Shade planting'),('gravel','Gravel (new)'),('deck','Timber deck')]
    for k,n in names:
        if A.get(k,0)<.5: continue
        a=A[k]; W(f'<rect x="{X}" y="{y-2.7}" width="4.5" height="3.2" fill="{FILL[k]if k in("lawn","meadow","planting","shade") else C[k]}" stroke="#8d8d84" stroke-width=".15"/>'); T(X+7,y,n,3.0,'start',halo=False); T(X+92,y,'%d m²'%round(a),3.0,'end',halo=False); y+=4.8
    if d.get('seat'):
        y+=4; T(X,y,'Lounge on a clear 21 June (calculated)',3.0,'start',700,halo=False); y+=5
        for a in sunline(d['seat']): T(X,y,a,3.0,'start',halo=False); y+=4.6
    y=262
    for i in range(5): W(f'<rect x="{X+i*8}" y="{y}" width="8" height="1.6" fill="{"#26312b" if i%2==0 else "#fffefb"}" stroke="#26312b" stroke-width=".2"/>')
    T(X,y+5,'0',2.6,halo=False);T(X+40,y+5,'5 m',2.6,halo=False);T(X,y+10.5,'1:125 when printed on A3 at 100%',2.6,'start',halo=False);T(X,y+14.5,'24 December 2026. Sizes in metres; see "Today" for',2.6,'start',halo=False);T(X,y+18.3,'which positions are estimates.',2.6,'start',halo=False)
    W(f'<g transform="translate(400,{y-2}) rotate({math.degrees(math.atan2(-.539,.842)):.1f})"><path d="M0 -9L3 4L0 1.6L-3 4Z" fill="#26312b"/><text y="-10.5" font-size="3.4" text-anchor="middle" font-weight="700">N</text></g>')
    W('</svg>'); open(f'{OUT}/plan-{name}.svg','w').write('\n'.join(o)); return A,G
def checks(key,G):
    d=D[key]; bad=[]
    at_=lambda x,y:G.get((int((x-U0)/.1),int(y/.1)))
    if d.get('fire'):
        fx,fy=d['fire']; hd=min(SUN.seg((fx,fy),a,b) for a,b in zip(HOUSE,HOUSE[1:]+HOUSE[:1])); con=min(math.dist((fx,fy),c[:2])-c[2] for c in CONIF); yg=min(math.dist((fx,fy),c[:2]) for c in YOUNG); hg=min(SUN.seg((fx,fy),a,b) for a,b in zip(HEDGE,HEDGE[1:]))-1
        print(f'  fire: house {hd:.1f} conifer edge {con:.1f} young tree {yg:.1f} hedge {hg:.1f}'); bad+=[n for n,v,m in(('house',hd,5),('conifer',con,5),('young',yg,3),('hedge',hg,3)) if v<m]
    for h in d['hard']:
        if isinstance(h,Poly) and h.o.get('name'):
            b=min(SUN.seg(p,a,c) for p in h.p for a,c in zip(HEDGE,HEDGE[1:])); print(f"  {h.o['name']}: {b:.2f} m to boundary")
            if key=='b' and b<2.5: bad.append('pergola <2.5')
        for x,y,r in YOUNG+[HAZEL[:2]+(.3,),OLD[:2]+(.3,)]+[c[:2]+(.3,) for c in CONIF]:
            if any(h.has(x+r*math.cos(t),y+r*math.sin(t)) for t in(0,1,2,3,4,5,6)): bad.append(f'{h.k} hits tree {x,y}')
    if d.get('pergola'):
        x0,y0,x1,y1=d['pergola']; b=min(SUN.seg(p,a,c) for p in((x0,y0),(x1,y0),(x1,y1),(x0,y1)) for a,c in zip(HEDGE,HEDGE[1:]))
        print(f'  pergola {x1-x0:.1f} x {y1-y0:.1f}: {b:.2f} m to boundary'); bad+=['pergola <2.5'] if b<2.5 else []
    R=[(n,x-w/2,y-h/2,x+w/2,y+h/2) for n,x,y,w,h in d['beds']]+[('compost',d['compost'][0]-.4,d['compost'][1]-.4,d['compost'][0]+.4,d['compost'][1]+.4)]
    for i,a in enumerate(R):
        for b in R[i+1:]:
            if a[1]<b[3] and b[1]<a[3] and a[2]<b[4] and b[2]<a[4]: bad.append(f'{a[0]} overlaps {b[0]}')
    print('  growing area %.2f m2'%sum(w*h for _,_,_,w,h in d['beds'])); g=[q for q in R if q[0] in('Herbs','Strawb.','Vegetables')]; print('  bed group %.2f x %.2f, aisle %.2f'%(29.05-min(q[1] for q in g),max(q[4] for q in g)-1.3,min(q[1] for q in g if q[0]!='Vegetables')-max(q[3] for q in g if q[0]=='Vegetables'))); print('  PROBLEMS:',bad or 'none')
if __name__=='__main__':
    for k in (sys.argv[1:] or D):
        A,G=draw(k); print(k,{a:round(b) for a,b in sorted(A.items())},'total',round(sum(A.values()))); checks(k,G)
        if D[k].get('seat'): print('  sun',sunline(D[k]['seat']))
