"""Hours of direct sun a day at grass level in the west part of the garden, for two hedge heights. Over-optimistic beside the
west gable: it gives about 5 h in June where at most 1 h is seen on site (see ../README.md)."""
import math,sun as M
def lit(p,el,az,hh,nb):
    e,n=math.sin(az),math.cos(az);du,dv=.842*e-.539*n,-.539*e-.842*n
    s=.15
    while s<60:
        x,y,z=p[0]+s*du,p[1]+s*dv,.1+s*math.tan(el)
        if z>12: return True
        if z<M.roof(x,y): return False
        if any(z<h and math.hypot(x-a,y-b)<r and (h>5 or z>1.3) for a,b,r,h in M.TREES): return False
        if z<hh and any(M.seg((x,y),q,w)<.9 for f in M.S['fences'] for q,w in zip(f['points'],f['points'][1:])): return False
        # assumed row of 8 m houses across the street, 16 m beyond the street hedge (gaps ignored = worst case)
        if nb and x<-23 and z<8: return False
        s+=.15
    return True
P=[('gable strip N',(-2.5,2)),('gable strip mid',(-2.5,5)),('gable strip S',(-2.5,8)),('west bed at gable',(-4.7,5)),('west bed south',(-4.4,14)),('by young trees',(-2,13)),('lawn by bedroom wall',(3,10.5)),('west lawn centre',(1,16)),('fire circle',(4.2,19.8)),('lounge',(13.6,18.8))]
print('hours of direct sun at grass level, clear day'.ljust(24))
for hh,nb,t in((2.0,0,'hedge 2.0 m, no neighbours'),(3.0,0,'hedge 3.0 m'),(3.0,1,'hedge 3.0 m + houses across street')):
    print(t.ljust(38),'21Jun 1May/Aug12 21Mar/Sep 21Dec')
    for n,p in P:
        r=[]
        for d,e in((23.4,-2),(15,0),(0,0),(-23.4,2)):
            r.append(sum(lit(p,*M.sun(d,e,h/4),hh,nb) for h in range(20,90) if M.sun(d,e,h/4)[0]>.03)/4)
        print('  '+n.ljust(36),'   '.join('%5.1f'%x for x in r))
