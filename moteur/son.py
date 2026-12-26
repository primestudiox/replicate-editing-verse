"""Musique et bruitages crees par calcul (aucun echantillon exterieur), cales sur les scenes, plus la voix."""
import numpy as np, scipy.signal as ss, scipy.io.wavfile as wf, subprocess
SR=48000; rng=np.random.default_rng(3); B=60/112
tt=lambda d:np.arange(int(d*SR))/SR
def filtre(x,f,t): return ss.sosfilt(ss.butter(2,f,t,fs=SR,output='sos'),x,axis=0)
bp=lambda x,a,b:filtre(x,[a,b],'band'); lp=lambda x,f:filtre(x,f,'low'); hp=lambda x,f:filtre(x,f,'high'); bruit=lambda d:rng.standard_normal(int(d*SR)); hz=lambda m:440*2**((m-69)/12)
def fin(x,ms=12): n=int(ms*SR/1000); x=x.copy(); x[-n:]*=np.linspace(1,0,n); return x
class Piste:
    def __init__(s,n): s.b=np.zeros((n,2))
    def met(s,x,t,g=1,pan=0.):
        i=int(t*SR); x=np.stack([x*np.cos((pan+1)*np.pi/4),x*np.sin((pan+1)*np.pi/4)],1)*1.2 if x.ndim==1 else x
        if i<0: x=x[-i:]; i=0
        n=min(len(x),len(s.b)-i)
        if n>0: s.b[i:i+n]+=x[:n]*g
def kick(): t=tt(.36); return fin(np.tanh(1.6*np.sin(2*np.pi*np.cumsum(52+110*np.exp(-t*38))/SR)*np.exp(-t*9)))
def clap(): t=tt(.3); return fin(bp(bruit(.3),850,5200)*(np.exp(-t*200)*.6+np.exp(-np.maximum(t-.02,0)*21)*(t>.02)))
def shaker(): t=tt(.09); return bp(bruit(.09),5500,13000)*np.minimum(t/.018,1)*np.exp(-t*48)
def basse(m,d=.5): t=tt(d); p=2*np.pi*np.cumsum(hz(m)*(1+.55*np.exp(-t*42)))/SR; return fin(np.tanh(2.1*(np.sin(p+1.7*np.exp(-t*14)*np.sin(p*1.5))+.3*np.sin(2*p)*np.exp(-t*12))*np.exp(-t*4.6)),20)
def kalimba(m,d=1.1): t=tt(d); f=hz(m); return fin((np.sin(2*np.pi*f*t)*np.exp(-t*5)+.32*np.sin(2*np.pi*f*2.99*t)*np.exp(-t*17)+.15*np.sin(2*np.pi*f*5.9*t)*np.exp(-t*34))*np.minimum(t/.0012,1),40)
def nappe(ms,d,c): t=tt(d); x=lp(sum(ss.sawtooth(2*np.pi*hz(m+k)*t+m+k*9) for m in ms for k in(-.08,.08)),c)/len(ms)/2; return x*np.clip(np.minimum(t/.12,(d-t)/.18),0,1)
def souffle(d,a,b,pic=.5): n=int(d*SR); t=np.linspace(0,1,n); x=bruit(d); q=[lp(hp(x,f*.6),f*1.6) for f in np.geomspace(a,b,5)]; w=np.exp(-((t[None]-pic)*0+np.abs(np.interp(t,[0,pic,1],[0,4,1])[None]-np.arange(5)[:,None]))**2); y=(np.array(q)*w).sum(0)*np.where(t<pic,(t/pic)**2.2,((1-t)/(1-pic+1e-9))**1.6); return y/np.abs(y).max()
def pop(f=560): t=tt(.09); return np.sin(2*np.pi*np.cumsum(f*(1+1.1*np.exp(-t*60)))/SR)*np.exp(-t*45)
def choc(f=46,d=1.1): t=tt(d); return fin(np.tanh(1.8*np.sin(2*np.pi*np.cumsum(f+70*np.exp(-t*22))/SR)*np.exp(-t*4.2))+.3*lp(bruit(d),900)*np.exp(-t*26))
def neon():
    t=tt(.45); x=bp(np.sign(np.sin(240*np.pi*t))*.5+ss.sawtooth(480*np.pi*t)*.4,700,6500); e=sum(((t>=a)&(t<a+l))*np.exp(-(t-a)*k) for a,l,k in((0,.05,25),(.085,.05,25),(.165,.28,9))); return fin(x*e)
def cloche(fs,d=.9): t=tt(d); return fin(sum(np.sin(2*np.pi*f*t)*np.exp(-t*(6+i*2.5))/(1+i*.7) for i,f in enumerate(fs)),60)
def voix(video,n):
    p=subprocess.run(['ffmpeg','-v','error','-i',video,'-vn','-ac','1','-ar',str(SR),'-af','highpass=f=80,afftdn=nf=-28,acompressor=threshold=-20dB:ratio=3:attack=8:release=120','-f','f32le','-'],capture_output=True)
    x=np.frombuffer(p.stdout,np.float32).astype(float)
    if len(x)<SR*.2 or np.abs(x).max()<.003: return None
    x=np.pad(x[:n],(0,max(0,n-len(x)))); q=np.sort(np.abs(x))[int(len(x)*.97)]; return np.clip(x/max(q,.004)*.42,-1,1)
def creer(sc,duree,sortie,video=None,musique=True,entree=None):
    n=int(duree*SR); mu,fr,fx=Piste(n),Piste(n),Piste(n); coups=[]
    ill=[c['debut'] for c in sc if c['type']=='illustration']; drop=ill[0] if ill else duree*.45; fin_ill=max([c['fin'] for c in sc if c['type']=='illustration'],default=duree*.8); der=sc[-1]['debut']
    if musique:
        t0=drop-B*np.floor(drop/B); nb=int((duree-t0)/B); nd=round((drop-t0)/B); A=[[57,60,64,71],[53,57,60,67],[55,60,64,67],[55,59,62,69]]; R=[45,41,48,43]; mel=[0,3,1,2,3,1,2,0]
        for b in range(-1,nb):
            t=t0+b*B; k=((b-nd)//4)%4; plein=drop-.01<=t<fin_ill-.05; acc=A[k]
            if t<der-B*.5 or plein:
                fr.met(kick(),t,.8 if plein else .6); coups.append(t)
                if (b-nd)%2: fr.met(clap(),t,.5 if plein else .28)
                for q in range(4): fr.met(shaker(),t+q*B/4,(.24 if plein else .15)*(1 if q%2 else .6),.3)
            for q,o in enumerate((0,.75)): m=acc[mel[(b*2+q)%8]]+12; mu.met(kalimba(m),t+o*B,.36,.3*np.sin(b*1.9+q))
            if (b-nd)%4==0: mu.met(nappe(acc,4*B+.1,1900 if plein else 1000),t,.26)
            if plein:
                for o,iv in {0:((0,0),(.75,0)),1:((.25,7),),2:((0,0),(.75,12)),3:((.25,10),(.5,7))}[(b-nd)%4]: mu.met(basse(R[k]+iv),t+o*B,.6)
            elif (b-nd)%2==0: mu.met(basse(R[k],.45),t,.34)
        mu.met(basse(33,1.3),der,.7); [mu.met(kalimba(m,1.5),der+i*.01,.3) for i,m in enumerate((69,76,81,84))]
    fx.met(choc(d=.9),0,.45)
    for i,c in enumerate(sc):
        t=c['debut']; e=entree(i) if entree else 'coupe'; ty=c['type']
        if i and e=='glisse': fx.met(souffle(.6,240,4200),t-.3,.62)
        elif i and e=='flou': fx.met(souffle(.55,160,2400),t-.28,.55); fx.met(choc(48,.6),t+.04,.3)
        elif i: fx.met(souffle(.3,500,4200,.6),t-.18,.28); fx.met(pop(900),t,.12)
        if ty=='prix' and c.get('grand'): [fx.met(pop(900*2**(q/6)),t+.16+q*.05,.2,-.3+.15*q) for q in range(5)]; fx.met(cloche([2093,2637,4186]),t+.4,.12)
        elif ty=='carte': fx.met(pop(430),t+.05,.18); fx.met(choc(60,.4),t+.32,.35); fx.met(bp(bruit(.22),2200,8500)*np.sin(np.pi*tt(.22)/.22),t+.62,.12)
        else:
            if c.get('neon'): fx.met(neon(),t+.25,.34)
            elif c.get('grand'): fx.met(pop(470),t+.12,.24)
            if c.get('script'): fx.met(bp(bruit(.22),2200,8500)*np.sin(np.pi*tt(.22)/.22),t+.35,.12)
        if c.get('legende') and ty=='presentateur': fx.met(cloche([1568,3136],.5),t+.05,.08)
    if ill: fx.met(souffle(.8,350,7000,.97),drop-.78,.3); fx.met(choc(42,1.2),drop,.6)
    fx.met(choc(40,1.4),der,.6); duck=np.ones(n)
    for k in coups: i=int(k*SR); t=tt(.3); 
    for k in coups:
        i=max(int(k*SR),0); q=1-.5*np.exp(-tt(.3)*13); m=min(len(q),n-i)
        if m>0: duck[i:i+m]=np.minimum(duck[i:i+m],q[:m])
    ir=np.stack([bp(bruit(1.3),250,7000)*np.exp(-tt(1.3)*4.5) for _ in(0,1)],1); ir/=np.sqrt((ir**2).sum(0)); rev=lambda x:np.stack([ss.fftconvolve(x[:,c],ir[:,c])[:n] for c in(0,1)],1)
    m=mu.b*duck[:,None]; m=(m+rev(m)*.3+fr.b*.9)*.6; f=fx.b+rev(fx.b)*.18; v=voix(video,n) if video else None
    if v is not None:
        e=ss.sosfiltfilt(ss.butter(1,3.5,'low',fs=SR,output='sos'),np.abs(v)).clip(0); g=1-.70*np.clip(e/.045,0,1); m*=g[:,None]; f*=(1-.45*np.clip(e/.045,0,1))[:,None]; print('voix trouvee : musique baissee sous la parole',flush=True)
    else: print('pas de voix : musique seule',flush=True)
    x=m+f*.75+(v[:,None] if v is not None else 0); x*=np.interp(np.arange(n)/SR,[0,duree-.45,duree],[1,1,0])[:,None]; x=np.tanh(x); wf.write(sortie,SR,(x/max(np.abs(x).max(),1e-6)*.93*32767).astype(np.int16))
