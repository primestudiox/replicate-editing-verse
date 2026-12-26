"""Replicate Editing Verse - moteur de montage 2D (sans 3D).
   python3 monter.py verifier            outils presents ?
   python3 monter.py parole VIDEO        moments ou la personne parle (pour caler les scenes)
   python3 monter.py apercu PROJET.json  une planche avec toutes les scenes
   python3 monter.py rendre PROJET.json  la video finale"""
import sys, os, json, math, subprocess, re
ICI=os.path.dirname(os.path.abspath(__file__)); W,H,FPS=1080,1920,30
def verifier():
    ok=True
    for m,p in (('cv2','opencv-python-headless'),('numpy','numpy'),('scipy','scipy'),('PIL','pillow'),('onnxruntime','onnxruntime')):
        try: __import__(m); print('ok     ',m)
        except ImportError: ok=False; print('MANQUE ',m,'-> pip install --break-system-packages',p)
    from shutil import which
    if not which('ffmpeg'): ok=False; print('MANQUE  ffmpeg -> pip install imageio-ffmpeg, ou apt-get install ffmpeg')
    print('PRET' if ok else 'A COMPLETER'); return ok
def parole(v):
    d=float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',v],capture_output=True,text=True).stdout)
    o=subprocess.run(['ffmpeg','-hide_banner','-i',v,'-af','highpass=f=120,silencedetect=noise=-32dB:d=0.18','-f','null','-'],capture_output=True,text=True).stderr
    a=0.; print('duree',round(d,2))
    for s,e in re.findall(r'silence_start: ([\d.-]+)[\s\S]*?silence_end: ([\d.]+)',o)+[(d,d)]:
        if float(s)-a>.12: print(f'parle de {a:.2f} a {float(s):.2f}')
        a=float(e)
if len(sys.argv)>1 and sys.argv[1]=='verifier': sys.exit(0 if verifier() else 1)
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0,ICI); import detourer, son
P=os.path.join(ICI,'..','polices'); TITRE,SCRIPT=P+'/titre.ttf',P+'/script.ttf'
cl=lambda x,a=0.,b=1.:max(a,min(b,x)); u=lambda t,a,b:cl((t-a)/(b-a)); doux=lambda x:1-(1-x)**3; tres=lambda x:1-(1-x)**5
lerp=lambda a,b,x:a+(b-a)*x
def io(x): return .5*(2*x)**3 if x<.5 else 1-.5*(2-2*x)**3
def rebond(x,s=1.8): x-=1; return 1+x*x*((s+1)*x+s)
def hexa(c): c=c.lstrip('#'); return tuple(int(c[i:i+2],16) for i in (0,2,4))
# ---------------------------------------------------------------- calques (BGRA premultiplie)
def over(d,s,op=1.):
    if op<1: s=cv2.convertScaleAbs(s,alpha=op)
    i=cv2.bitwise_not(cv2.extractChannel(s,3)); return cv2.add(s[...,:3],cv2.multiply(d,cv2.merge([i]*3),scale=1/255.))
def pose(d,im,cx,cy,s=1.,rot=0.,op=1.,flou=0.):
    if op<=.004: return d
    if flou>.6: im=cv2.GaussianBlur(im,(0,0),flou)
    h,w=im.shape[:2]; a=math.radians(rot); c,q=math.cos(a)*s,math.sin(a)*s; M=np.array([[c,-q,cx-c*w/2+q*h/2],[q,c,cy-q*w/2-c*h/2]])
    p=M@np.array([[0,w,w,0],[0,0,h,h],[1,1,1,1.]]); x0,x1=int(max(0,p[0].min()-1)),int(min(d.shape[1],p[0].max()+2)); y0,y1=int(max(0,p[1].min()-1)),int(min(d.shape[0],p[1].max()+2))
    if x1<=x0 or y1<=y0: return d
    M[0,2]-=x0; M[1,2]-=y0; d[y0:y1,x0:x1]=over(d[y0:y1,x0:x1],cv2.warpAffine(im,M,(x1-x0,y1-y0),flags=cv2.INTER_AREA if s<.55 else cv2.INTER_LINEAR),op); return d
def lettres(t,police,taille,serre=0.,marge=70):
    f=ImageFont.truetype(police,int(taille)); x=0; pos=[]
    for i,c in enumerate(t): pos.append(x); x+=(f.getlength(t[i:i+2])-f.getlength(t[i+1:i+2]) if i+1<len(t) else f.getlength(c))+serre*taille
    asc,des=f.getmetrics(); im=Image.new('L',(int(x+2*marge+taille*.3),asc+des+2*marge)); dr=ImageDraw.Draw(im)
    if serre==0: dr.text((marge,marge),t,font=f,fill=255); m=np.array(im)
    else:
        m=np.zeros((im.size[1],im.size[0]),np.uint8)
        for c,p in zip(t,pos): g=Image.new('L',im.size); ImageDraw.Draw(g).text((marge+p,marge),c,font=f,fill=255); m=np.maximum(m,np.array(g))
    x=np.where(m.max(0)>8)[0]; y0=0; m=m[:,max(0,x[0]-marge):x[-1]+marge]; m=cv2.copyMakeBorder(m,0,0,max(0,marge-x[0]),max(0,x[-1]+marge-m.shape[1]-max(0,x[0]-marge)),cv2.BORDER_CONSTANT)   # centre exact
    return m.astype(np.float32)/255
def ajuste(t,police,taille,serre,large):
    f=ImageFont.truetype(police,int(taille)); l=f.getlength(t)+serre*taille*len(t); return taille*min(1,large/max(l,1))
def texte(t,police,taille,coul,serre=0.,ombre=9,op=.5,large=W*.88):
    m=lettres(t,police,ajuste(t,police,taille,serre,large),serre); s=cv2.GaussianBlur(np.roll(m,5,0),(0,0),ombre)*op*(1-m); r,v,b=coul
    return np.clip(np.dstack([b*m,v*m,r*m,255*(m+s)]),0,255).astype(np.uint8)
def neon(t,police,taille,coul,large=W*.82):
    m=lettres(t,police,ajuste(t,police,taille,0,large),0,marge=150); c=np.array(coul,np.float32)
    g=np.clip(cv2.GaussianBlur(m,(0,0),7)*.75+cv2.GaussianBlur(m,(0,0),18)*.7+cv2.GaussianBlur(m,(0,0),48)*.9,0,1)*(1-m); k=cv2.GaussianBlur(cv2.erode(m,np.ones((5,5))),(0,0),2.2)[...,None]*.72
    rgb=(c*(1-k)+np.array((255,255,235),np.float32)*k)*m[...,None]+c*g[...,None]; return np.clip(np.dstack([rgb[...,2],rgb[...,1],rgb[...,0],255*(m+g)]),0,255).astype(np.uint8)
def clignote(x): return 0. if x<0 else .75 if x<.045 else .12 if x<.085 else .95 if x<.125 else .35 if x<.165 else 1.
def legende(t,coul):       # "On recupere tes *colis*" : le mot entre * passe en script de couleur
    m=[(a,i%2) for i,a in enumerate(t.split('*')) if a.strip()]
    def ligne(k):
        x=0; pos=[]
        for a,s in m:
            f=ImageFont.truetype(SCRIPT if s else TITRE,int((118 if s else 76)*k)); pos.append((a.strip(),s,f,x)); x+=f.getlength(a.strip())-(0 if s else .02*f.size*len(a.strip()))+24*k
        return pos,x-24*k
    pos,l=ligne(1); k=min(1,W*.9/l); pos,l=ligne(k); im=np.zeros((260,int(l)+140,4),np.float32)
    for a,s,f,x in pos:
        g=Image.new('L',(im.shape[1],260)); d=ImageDraw.Draw(g); px=70+x
        if s: d.text((px,158),a,font=f,fill=255,anchor='ls')
        else:
            for i,c in enumerate(a): d.text((px,150),c,font=f,fill=255,anchor='ls'); px+=(f.getlength(a[i:i+2])-f.getlength(a[i+1:i+2]) if i+1<len(a) else f.getlength(c))-.02*f.size
        q=np.array(g).astype(np.float32)/255; r=coul if s else (255,255,255); im=im*(1-q[...,None])+np.dstack([r[2]*q,r[1]*q,r[0]*q,255*q])
    a=im[...,3]/255; s=cv2.GaussianBlur(np.roll(a,4,0),(0,0),8)*.8*(1-a); im[...,3]+=255*s; return np.clip(im,0,255).astype(np.uint8)
# ---------------------------------------------------------------- decors
def studio(haut,bas,lumiere,cx,cy):
    y,x=np.mgrid[0:H:4,0:W:4].astype(np.float32); v=(y/H)[...,None]; b=np.array(haut,np.float32)*(1-v)+np.array(bas,np.float32)*v; g=np.exp(-(((x-cx)/760)**2+((y-cy)/900)**2))[...,None]
    b=cv2.resize(b*(1-g)+np.array(lumiere,np.float32)*g,(W,H),interpolation=cv2.INTER_CUBIC)+np.random.default_rng(1).normal(0,1.5,(H,W,1)); return np.clip(b[...,::-1],0,255).astype(np.uint8)
def carton(w,h,r): m=np.zeros((h,w),np.uint8); cv2.rectangle(m,(r,0),(w-r,h),255,-1); cv2.rectangle(m,(0,r),(w,h-r),255,-1); [cv2.circle(m,p,r,255,-1,cv2.LINE_AA) for p in ((r,r),(w-r-1,r),(r,h-r-1),(w-r-1,h-r-1))]; return m
class Lecteur:             # lit les images dans l'ordre, une seule en memoire
    def __init__(s,f,gris=False,couvrir=False,boucle=False): s.f,s.c,s.i,s.d,s.couvrir,s.boucle=f,cv2.VideoCapture(f),-1,None,couvrir,boucle; s.n=int(s.c.get(7)) or 1; s.fps=s.c.get(5) or 30; s.gris=gris
    def a(s,k):
        k=int(k); k=(k%s.n if s.boucle else min(max(k,0),s.n-1))
        if k<s.i or k>s.i+90: s.c.set(1,k); s.i=k-1
        while s.i<k:
            ok,d=s.c.read(); s.i+=1
            if not ok: break
            s.d=d
        d=s.d
        if d is None: return np.full((H,W,3),40,np.uint8)
        if s.gris: return d[...,0]
        if s.couvrir: h,w=d.shape[:2]; z=max(W/w,H/h); q=cv2.resize(d,(math.ceil(w*z),math.ceil(h*z)),interpolation=cv2.INTER_AREA if z<1 else cv2.INTER_CUBIC); y,x=(q.shape[0]-H)//2,(q.shape[1]-W)//2; d=q[y:y+H,x:x+W]
        return d
class Photo:
    def __init__(s,f): s.im=cv2.imread(f); h,w=s.im.shape[:2]; z=max(W/w,H/h); q=cv2.resize(s.im,(math.ceil(w*z),math.ceil(h*z)),interpolation=cv2.INTER_AREA if z<1 else cv2.INTER_CUBIC); y,x=(q.shape[0]-H)//2,(q.shape[1]-W)//2; s.im=q[y:y+H,x:x+W]; s.fps=30
    def a(s,k): return s.im
def zoom(im,z,dx=0,dy=0): return im if abs(z-1)<1e-4 and not dx and not dy else cv2.warpAffine(im,np.array([[z,0,W/2*(1-z)+dx],[0,z,H/2*(1-z)+dy]]),(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT)
# ---------------------------------------------------------------- montage
class Montage:
    def __init__(s,fichier):
        s.p=json.load(open(fichier,encoding='utf-8')); s.base=os.path.dirname(os.path.abspath(fichier)); st=json.load(open(os.path.join(ICI,'..','styles',s.p.get('style','studio-neon'),'style.json'),encoding='utf-8'))
        s.coul=hexa(s.p.get('couleur',st['couleur'])); s.sc=sorted(s.p['scenes'],key=lambda x:x['debut']); f=s.p.get('fond',st['fond']); s.mur=studio(*[hexa(c) for c in f],250,1500); s.mur2=studio(*[hexa(c) for c in f],900,1350)
        s.video=s.ch(s.p['video']); s.trav=os.path.join(s.base,'travail'); os.makedirs(s.trav,exist_ok=True); s.n=int(round(s.sc[-1]['fin']*FPS)); s.verif(); s.sources={}
        s.perso(); s.prepare(); g=np.random.default_rng(9); s.grain=[cv2.resize(g.normal(128,4.2,(H//2+20,W//2+20)).clip(0,255).astype(np.uint8),(W+40,H+40)) for _ in range(5)]
        y,x=np.mgrid[0:H,0:W].astype(np.float32); v=1-.18*np.clip(((x-W/2)/(W*.75))**2+((y-H/2)/(H*.72))**2-.25,0,1); s.vig=cv2.merge([(v*255).astype(np.uint8)]*3)
        b=1-.36*np.exp(-((np.arange(H)[:,None]/H-.70)/.075)**2); s.ombre=cv2.merge([np.repeat((b*255).astype(np.uint8),W,1)]*3)
    def ch(s,f): return f if os.path.isabs(f) else os.path.join(s.base,f)
    def verif(s):
        t=0
        for i,c in enumerate(s.sc):
            if abs(c['debut']-t)>.05: raise SystemExit(f"Scene {i+1} : commence a {c['debut']} alors que la precedente finit a {t}")
            if c['type'] not in ('carte','presentateur','prix','illustration'): raise SystemExit(f"Scene {i+1} : type inconnu {c['type']}")
            f=c.get('illustration')
            if f and not os.path.exists(s.ch(f)): raise SystemExit(f"Scene {i+1} : fichier introuvable {f}")
            if c['type'] in('carte','illustration') and not f: c['type']='presentateur'     # pas d'image : on garde la personne
            t=c['fin']
    def perso(s):
        pl=[(c['debut'],c['fin']) for c in s.sc if c['type']=='presentateur']; s.P=None
        if not pl: return
        cle=os.path.join(s.trav,'cle.txt'); v=f"{s.video}|{os.path.getmtime(s.video)}|{pl}"
        if not os.path.exists(cle) or open(cle).read()!=v: detourer.detourer(s.video,s.trav,pl); open(cle,'w').write(v)
        s.P,s.M=Lecteur(s.trav+'/personne.mkv'),Lecteur(s.trav+'/masque.mkv',True); hx,hy,bord=[],[],0
        for a,b in pl:
            for t in np.linspace(a+.1,b-.1,5):
                m=s.M.a(t*30)>128; l=np.where(m.sum(1)>m.shape[1]*.01)[0]
                if len(l)==0: continue
                hy.append(l[0]); z=m[l[0]:l[0]+int((m.shape[0]-l[0])*.28)]; hx.append(np.where(z)[1].mean()); bord=max(bord,m[:,:6].any(1).mean(),m[:,-6:].any(1).mean())
        if not hy: raise SystemExit("Personne non trouvee : verifier la video")
        h,w=m.shape; s.hx,s.hy=float(np.median(hx)),float(np.median(hy)); s.haut=.325*H; s.k=(H*1.015-s.haut)/(h-s.hy)
        if bord>.03: s.k=max(s.k,W/w*1.0); s.cx=W/2 if w*s.k<W*1.12 else None
        else: s.cx=None
        s.pw,s.ph=w,h; print(f'cadrage : echelle {s.k:.2f}, tete a {100*s.haut/H:.0f} %',flush=True)
        r=np.arange(h)[:,None]; y=s.haut+(r-s.hy)*s.k; s.chute=(1-.42*np.clip((y-H*.60)/(H*.34),0,1)).astype(np.float32)[...,None]
    def prepare(s):
        for i,c in enumerate(s.sc):
            B=(255,255,255); ty=c['type']; n=c.get('neon')
            c['_p']=texte(c['petit'],TITRE,86,B,-.035,6,.4) if c.get('petit') else None
            c['_g']=texte(c['grand'],TITRE,300 if ty!='carte' else 236,B,-.05,12,.32,large=W*(.88 if ty!='carte' else .74)) if c.get('grand') else None
            c['_s']=texte(c['script'],SCRIPT,250 if ty!='carte' else 200,s.coul,0,11,.65,large=W*.74) if c.get('script') else None
            c['_n']=neon(n,SCRIPT,330,s.coul) if n else None; c['_l']=legende(c['legende'],s.coul) if c.get('legende') else None
            if c.get('illustration'): f=s.ch(c['illustration']); c['_i']=Photo(f) if f.lower().endswith(('.jpg','.jpeg','.png','.webp')) else Lecteur(f,couvrir=True,boucle=True)
        s.masq=carton(W,H,74); o=cv2.copyMakeBorder(s.masq,140,140,140,140,cv2.BORDER_CONSTANT); s.omb=np.dstack([np.zeros(o.shape+(3,),np.uint8),(cv2.GaussianBlur(o,(0,0),42)*.42).astype(np.uint8)])
    def personne(s,d,t,z=1.,dx=0.,flou=0.):
        c,m=s.P.a(t*30),s.M.a(t*30); m=cv2.LUT(m,np.clip((np.arange(256)-14)*255/228,0,255).astype(np.uint8)); c=np.clip(c*s.chute,0,255).astype(np.uint8)
        b=cv2.copyMakeBorder(np.dstack([cv2.multiply(c,cv2.merge([m]*3),scale=1/255.),m]),0,80,0,0,cv2.BORDER_REPLICATE); o=cv2.GaussianBlur(cv2.resize(m,(s.pw//8,s.ph//8),interpolation=cv2.INTER_AREA),(0,0),6)
        k=s.k*z; x=(s.cx if s.cx else W/2+(s.pw/2-s.hx)*s.k); y=s.haut+(s.ph/2-s.hy)*s.k; X=W/2+(x-W/2)*z+dx; Y=H+(y-H)*z
        d=pose(d,np.dstack([np.zeros(o.shape+(3,),np.uint8),(o*.34).astype(np.uint8)]),X+22,Y+28,k*8); return pose(d,b,X,Y+40*k,k,flou=flou)
    def scene(s,i,t):
        c=s.sc[i]; e=t-c['debut']; D=c['fin']-c['debut']; ty=c['type']
        if ty=='illustration':
            f=c['_i']; z=1+.09*(1-tres(cl(e/.3)))+(0 if c.get('fixe') else .02*e); d=zoom(f.a(e*f.fps),z).copy(); d=cv2.multiply(d,s.ombre,scale=1/255.) if c['_l'] is not None else d
            if e<.1: d=cv2.convertScaleAbs(d,alpha=1+.3*(1-e/.1),beta=8)
        elif ty=='carte':
            f=c['_i']; k=lerp(1.1,.84,tres(u(e,0,1.1))); d=s.mur.copy(); im=cv2.convertScaleAbs(f.a(e*f.fps),alpha=.52); d=pose(d,s.omb,W/2,H/2+36,k); d=pose(d,np.dstack([cv2.multiply(im,cv2.merge([s.masq]*3),scale=1/255.),s.masq]),W/2,H/2,k); y=H*.44
            if c['_p'] is not None: d=pose(d,c['_p'],W/2,y-190+14*(1-doux(u(e,.05,.2))),1,0,u(e,-.05,.06))
            if c['_g'] is not None: r=u(e,.3,.46); d=pose(d,c['_g'],W/2,y,lerp(1.16,1,doux(r)),0,u(e,.3,.38),12*(1-r))
            if c['_s'] is not None: r=doux(u(e,.62,.86)); q=c['_s'].copy(); q[:,int(q.shape[1]*lerp(.1,1,r)):]=0; d=pose(d,q,W/2,y+190,lerp(.94,1,r)) if e>.62 else d
        elif ty=='prix':
            d=zoom(s.mur2,1+.04*e/D); p=.05*io(u(e,D*.45,D*.45+.35)); y=H*.47
            if c['_p'] is not None: d=pose(d,c['_p'],W/2,y-240,1+p,0,u(e,.05,.17),5*(1-u(e,.05,.2)))
            if c['_g'] is not None: r=u(e,.14,.36); q=c['_g'].copy(); q[:,int(q.shape[1]*lerp(.12,1,doux(r))):]=0; d=pose(d,q,W/2,y+30*(1-doux(r)),1+p,0,u(e,.14,.2),7*(1-r)) if e>.14 else d
            if c['_s'] is not None: r=u(e,.5,.72); d=pose(d,c['_s'],W/2,y+240+24*(1-doux(r)),1+p,0,r,8*(1-r))
        else:
            pr=bool(c.get('gros_plan')); z=(1.34 if pr else 1.)+.035*e/max(D,1); dx=W*.17 if pr else 0
            if c.get('decor'): f=s.ch(c['decor']); s.sources.setdefault(f,cv2.convertScaleAbs(cv2.GaussianBlur((Photo(f) if f.lower().endswith(('.jpg','.jpeg','.png','.webp')) else Lecteur(f,couvrir=True)).a(0),(0,0),12),alpha=.72)); d=zoom(s.sources[f],1.12-.03*e/D).copy()
            else: d=zoom(s.mur if i%2 else s.mur2,1+(z-1)*.4).copy()
            if not pr:
                hy=s.haut-(z-1)*(H-s.haut); a=[c['_n'],c['_g']]; bas=hy-(52 if c['_n'] is not None else 95)
                if c['_g'] is not None and c['_n'] is None: r=u(e,.12,.34); d=pose(d,c['_g'],W/2,bas+36*(1-doux(r)),1,0,doux(r),10*(1-r)); hp=205
                elif c['_n'] is not None: d=pose(d,c['_n'],W/2,bas-28,1,-3,clignote(e-.25)); hp=235
                else: hp=60
                if c['_p'] is not None: d=pose(d,c['_p'],W/2,bas-hp,1,0,u(e,.02,.16))
            d=s.personne(d,t,z,dx)
            if pr:
                for k,(q,y) in enumerate(((c['_p'],.50),(c['_g'],.555),(c['_s'],.615))):
                    if q is not None: r=u(e,.12+.11*k,.28+.11*k); m=min(1,(W*(.50 if k==2 else .40)+140)/q.shape[1]); d=pose(d,q,58-70*m+q.shape[1]*m/2,H*y+26*(1-doux(r)),m*lerp(.92,1,doux(r)),0,r,7*(1-r))
            elif c['_s'] is not None: r=doux(u(e,.35,.58)); q=c['_s'].copy(); q[:,int(q.shape[1]*lerp(.1,1,r)):]=0; d=pose(d,q,W/2,H*(.84 if s.cx else .80),lerp(.94,1,r)) if e>.35 else d
        if c['_l'] is not None: r=u(e,.04,.17); d=pose(d,c['_l'],W/2,H*((.80 if s.cx else .745) if ty=='presentateur' else .70),lerp(.94,1,doux(r)),0,lerp(.2,1,r))
        return d
    def entree(s,i):
        c=s.sc[i]; a=s.sc[i-1]['type'] if i else ''; return c.get('entree') or ('coupe' if not i or c['type']=='illustration' or a=='illustration' else 'flou' if c.get('gros_plan') else 'glisse')
    def image(s,n):
        t=n/FPS; i=next((k for k,c in enumerate(s.sc) if t<c['fin']-1e-6),len(s.sc)-1); d=s.scene(i,t); c=s.sc[i]; T=.17
        for j,x in ((i,t-c['debut']),(i+1,t-c['fin'])):       # moitie entrante, moitie sortante
            if not 0<j<len(s.sc) or not -T<=x<T: continue
            if (j==i)!=(x>=0): continue
            q=s.entree(j); k=1-abs(x)/T; g=1 if j%2 else -1
            if q=='glisse': dx=(-g if x<0 else g)*W*.62*k**2.4; f=int(230*k**1.6)|1; d=cv2.blur(cv2.warpAffine(d,np.float32([[1,0,dx],[0,1,0]]),(W,H),borderMode=cv2.BORDER_REFLECT),(f,1)) if f>2 else d
            elif q=='flou': d=zoom(cv2.GaussianBlur(d,(0,0),.1+22*k**1.4),1+.12*k**2)
        d=cv2.multiply(d,s.vig,scale=1/255.); g=s.grain[n%5]; x,y=(n*37)%40,(n*23)%40; return cv2.addWeighted(d,1,cv2.merge([g[y:y+H,x:x+W]]*3),1,-128)
    def apercu(s):
        ts=[]; 
        for c in s.sc: ts+=[c['debut']+.12,(c['debut']+c['fin'])/2+.1*(c['fin']-c['debut']),c['fin']-.1]
        im=[cv2.resize(s.image(int(t*FPS)),(270,480),interpolation=cv2.INTER_AREA) for t in ts]; k=9
        while len(im)%k: im.append(np.zeros_like(im[0]))
        f=os.path.join(s.base,'apercu.jpg'); cv2.imwrite(f,np.vstack([np.hstack(im[a:a+k]) for a in range(0,len(im),k)]),[1,88]); print(f)
    def rendre(s):
        wav=os.path.join(s.trav,'son.wav'); son.creer(s.sc,s.n/FPS,wav,s.video if s.p.get('voix',True) else None,s.p.get('musique',True),s.entree); out=s.ch(s.p.get('sortie','video-finale.mp4')); deb=min(9000,int(26*8192/(s.n/FPS))-256)
        p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',wav,'-map','0:v','-map','1:a','-vf','scale=out_color_matrix=bt709:out_range=tv','-c:v','libx264','-preset','medium','-crf','20','-maxrate',f'{deb}k','-bufsize',f'{deb*2}k','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','192k','-af','loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000','-movflags','+faststart','-shortest',out],stdin=subprocess.PIPE)
        for n in range(s.n):
            p.stdin.write(cv2.cvtColor(s.image(n),cv2.COLOR_BGR2RGB).tobytes())
            if n%60==0: print(f'rendu {n}/{s.n}',flush=True)
        p.stdin.close(); p.wait(); print(out,f'{os.path.getsize(out)/1e6:.1f} Mo')
if __name__=='__main__':
    a=sys.argv[1:]; 
    if len(a)<2: print(__doc__)
    elif a[0]=='parole': parole(a[1])
    elif a[0] in('apercu','rendre'): getattr(Montage(a[1]),a[0])()
    else: print(__doc__)
