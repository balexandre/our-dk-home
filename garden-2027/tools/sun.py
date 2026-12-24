"""Hourly direct sun at spots in the garden, from data/home.json. Conifer positions and heights are guesses from photos.

Latitude and longitude are only roughly the region; set GARDEN_LAT and GARDEN_LON for an exact place."""
import json,math,os
S=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../data/home.json'),encoding='utf-8'))['site']
LAT,LON=float(os.environ.get('GARDEN_LAT',55.5)),float(os.environ.get('GARDEN_LON',12))
T=math.tan(math.radians(30))
def roof(x,y):
    h=0
    if -.45<x<17.09 and -.45<y<8.76: h=max(h,2.5+T*(4.605-abs(y-4.155)))
    if 6.19<x<15.39 and 4.155<y<12.12: h=max(h,2.5+T*(4.6-abs(x-10.79)))
    if 16.44<x<29.05 and -7.17<y<-1.32: h=max(h,2.6)
    return h
def seg(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy)))
    return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)
# centre, crown radius, height; the small weeping trees and the young fruit trees are left out
TREES=[(p['x'],p['y'],p['d']/2,p['h']) for k in('conifer','hazel','apple') for p in S['plants'] if p.get('species')==k and 'planted' not in p]
def blocked(x,y,z,skip=None):
    if z<roof(x,y): return True
    for i,(a,b,r,h) in enumerate(TREES):
        if i!=skip and z<h and math.hypot(x-a,y-b)<r and (h>5 or z>1.3): return True
    if z<2.2:
        for f in S['fences']:
            if any(seg((x,y),p,q)<.45 for p,q in zip(f['points'],f['points'][1:])): return True
    return False
def sun(dec,eot,cest):
    st=cest-2+LON/15+eot/60;H=math.radians(15*(st-12));d=math.radians(dec);L=math.radians(LAT)
    el=math.asin(math.sin(L)*math.sin(d)+math.cos(L)*math.cos(d)*math.cos(H))
    az=math.atan2(-math.cos(d)*math.sin(H),math.sin(d)*math.cos(L)-math.cos(d)*math.sin(L)*math.cos(H))
    return el,az%(2*math.pi)
def lit(p,el,az,skip=None):
    e,n=math.sin(az),math.cos(az);du,dv=.842*e-.539*n,-.539*e-.842*n
    s=.15
    while s<60:
        z=1+s*math.tan(el)
        if z>10: return True
        if blocked(p[0]+s*du,p[1]+s*dv,z,skip): return False
        s+=.15
    return True
SP={'patio (table)':(9.5,13.6),'west lawn mid':(-2.5,14.5),'west lawn south':(1,22),'south centre':(9,22),'south by conifers':(17,19),'SE by shed':(25.5,14),'by old tree W':(25,10.5),'veg beds':(27.4,5),'path E of terrace':(19.5,9)}
if __name__=='__main__':
    for nm,dec,eot in(('21 Jun',23.4,-2),('1 May / 12 Aug',15,0),('10 Sep',5,3)):
        hrs=[9,10,11,12,13,14,15,16,17,18,18.5,19,19.5,20,20.5,21,21.5]
        print(nm);print(' '*20,' '.join('%4.1f'%h for h in hrs))
        print('  sun height'.ljust(20),' '.join('%4d'%round(math.degrees(sun(dec,eot,h)[0])) for h in hrs))
        for k,p in SP.items():
            print(k.ljust(20),' '.join('   '+('-' if (s:=sun(dec,eot,h))[0]<.02 else 'S' if lit(p,*s) else '.') for h in hrs))
