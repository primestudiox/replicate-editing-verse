"""Detoure la personne : video -> <dossier>/personne.mkv (couleur) + <dossier>/masque.mkv (transparence).
   python3 detourer.py VIDEO DOSSIER [debut-fin,debut-fin]   (secondes ; seuls ces passages sont detoures)"""
import sys, os, subprocess, numpy as np, cv2, time
ICI=os.path.dirname(os.path.abspath(__file__))
def ecrire(chemin,w,h,fmt,crf): return subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt',fmt,'-s',f'{w}x{h}','-r','30','-i','-','-c:v','libx264','-preset','veryfast','-crf',str(crf),'-pix_fmt','yuv420p' if fmt!='gray' else 'gray',chemin],stdin=subprocess.PIPE)
def taille(v):
    o=subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width,height:stream_side_data=rotation','-of','default=nw=1',v],capture_output=True,text=True).stdout
    d=dict(l.split('=') for l in o.split() if '=' in l); w,h=int(d['width']),int(d['height'])
    return (h,w) if abs(int(float(d.get('rotation',0))))%180==90 else (w,h)
def detourer(video,dossier,plages=None):
    import onnxruntime as ort
    os.makedirs(dossier,exist_ok=True); w,h=taille(video); k=min(1,1920/max(w,h)); w,h=int(w*k)//2*2,int(h*k)//2*2
    o=ort.SessionOptions(); o.intra_op_num_threads=os.cpu_count() or 2
    S=ort.InferenceSession(os.path.join(ICI,'..','modeles','rvm_mobilenetv3_fp32.onnx'),o,providers=['CPUExecutionProvider'])
    p=subprocess.Popen(['ffmpeg','-v','error','-i',video,'-vf',f'fps=30,scale={w}:{h}','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
    C,M=ecrire(f'{dossier}/personne.mkv',w,h,'rgb24',14),ecrire(f'{dossier}/masque.mkv',w,h,'gray',12)
    zero=[np.zeros((1,1,1,1),np.float32)]*4; r=zero; dr=np.array([min(1,480/max(w,h)*1.35)],np.float32); n=0; actif=False; t0=time.time(); vide=np.zeros((h,w),np.uint8)
    while True:
        b=p.stdout.read(w*h*3)
        if len(b)<w*h*3: break
        t=n/30; dedans=plages is None or any(a-.4<=t<=z+.2 for a,z in plages); f=np.frombuffer(b,np.uint8).reshape(h,w,3)
        if dedans:
            x=f.astype(np.float32).transpose(2,0,1)[None]/255
            if not actif: r=zero
            for _ in range(1 if actif else 5): g,a,*r=S.run(None,{'src':x,'r1i':r[0],'r2i':r[1],'r3i':r[2],'r4i':r[3],'downsample_ratio':dr})
            C.stdin.write((g[0].transpose(1,2,0)*255).clip(0,255).astype(np.uint8).tobytes()); M.stdin.write((a[0,0]*255).clip(0,255).astype(np.uint8).tobytes())
        else: C.stdin.write(b); M.stdin.write(vide.tobytes())
        actif=dedans; n+=1
        if n%100==0: print(f'detourage {n} images, {time.time()-t0:.0f} s',flush=True)
    for q in (C,M): q.stdin.close(); q.wait()
    return n
if __name__=='__main__':
    pl=[tuple(map(float,x.split('-'))) for x in sys.argv[3].split(',')] if len(sys.argv)>3 else None
    print(detourer(sys.argv[1],sys.argv[2],pl),'images')
