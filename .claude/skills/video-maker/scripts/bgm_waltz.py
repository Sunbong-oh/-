import numpy as np, wave, sys
SR=44100; BPM=84; B=60/BPM; BAR=3*B
NB=39; T=NB*BAR+4.0
N=int(T*SR); L=np.zeros(N); R=np.zeros(N)
rng=np.random.default_rng(7)
def hz(n): return 440*2**((n-69)/12)
NOTE={'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
def m(s):
    acc=0
    if '#' in s: acc=1; s=s.replace('#','')
    if 'b' in s[1:]: acc=-1; s=s[0]+s[1:].replace('b','')
    return 12*(int(s[1:])+1)+NOTE[s[0]]+acc
def add(sig,t,pan=0.0,g=1.0):
    i=int(t*SR); j=min(N,i+len(sig))
    if j<=i: return
    s=sig[:j-i]*g
    L[i:j]+=s*np.sqrt((1-pan)/2); R[i:j]+=s*np.sqrt((1+pan)/2)
def env(n,a,d):
    t=np.arange(n)/SR; e=np.exp(-t/d); k=int(a*SR)
    if k>0: e[:k]*=np.linspace(0,1,k)
    return e
def piano(note,dur,vel=0.5):
    f=hz(note); n=int((dur+1.6)*SR); t=np.arange(n)/SR
    s=np.zeros(n)
    for h,a in enumerate([1,.45,.22,.12,.06,.03],1):
        s+=a*np.sin(2*np.pi*f*h*t*(1+0.0004*h*h))*np.exp(-t*(1.2+0.9*h)*(f/260)**0.3)
    e=env(n,0.004,1.4); rel=int(dur*SR)
    if rel<n: e[rel:]*=np.exp(-np.arange(n-rel)/SR/0.25)
    return s*e*vel*0.35
def mbox(note,vel=0.5):
    f=hz(note); n=int(2.2*SR); t=np.arange(n)/SR
    s=np.sin(2*np.pi*f*t)+0.35*np.sin(2*np.pi*f*4.03*t)*np.exp(-t*6)+0.15*np.sin(2*np.pi*f*2*t)
    return s*env(n,0.002,0.7)*vel*0.32
def pad(notes,dur,vel=0.25):
    n=int((dur+1.5)*SR); t=np.arange(n)/SR; s=np.zeros(n)
    for nt in notes:
        f=hz(nt)
        for dt in (-0.12,0,0.12):
            ff=f*2**(dt/12/10)
            s+=np.sin(2*np.pi*ff*t)+0.3*np.sin(2*np.pi*2*ff*t)+0.12*np.sin(2*np.pi*3*ff*t)
    a=int(0.8*SR); e=np.ones(n); e[:a]=np.linspace(0,1,a)**2
    r=int(dur*SR); e[r:]*=np.linspace(1,0,n-r)
    return s*e*vel*0.04/len(notes)*3
def bass(note,dur,vel=0.5):
    f=hz(note); n=int((dur+0.6)*SR); t=np.arange(n)/SR
    s=np.sin(2*np.pi*f*t)+0.25*np.sin(2*np.pi*2*f*t)
    e=env(n,0.01,1.2); r=int(dur*SR); e[r:]*=np.exp(-np.arange(n-r)/SR/0.15)
    return s*e*vel*0.3
def bell(note,vel=0.3):
    f=hz(note); n=int(3*SR); t=np.arange(n)/SR
    s=np.sin(2*np.pi*f*t)+0.5*np.sin(2*np.pi*f*2.76*t)*np.exp(-t*3)+0.25*np.sin(2*np.pi*f*5.4*t)*np.exp(-t*6)
    return s*env(n,0.002,1.1)*vel*0.18
CH={'C':['C3','E3','G3','C4','E4','G4'],'G':['G2','D3','G3','B3','D4','G4'],'G7':['G2','D3','F3','B3','D4','F4'],
    'Am':['A2','E3','A3','C4','E4','A4'],'F':['F2','C3','F3','A3','C4','F4'],'Em':['E2','B2','E3','G3','B3','E4'],
    'Dm7':['D3','A3','C4','F4','A4','D5'],'C7':['C3','E3','Bb3','C4','E4','G4'],'GB':['B2','D3','G3','B3','D4','G4'],
    'CE':['E2','C3','G3','C4','E4','G4'],'EmG':['G2','E3','G3','B3','E4','G4'],'Fadd9':['F2','C3','G3','A3','C4','F4']}
def bt(bar,beat=0): return bar*BAR+beat*B
MEL=[('G4',-1,.75),('G4',-.25,.25),('A4',0,1),('G4',1,1),('C5',2,1),('B4',3,2),('G4',5,.75),('G4',5.75,.25),
     ('A4',6,1),('G4',7,1),('D5',8,1),('C5',9,2),('G4',11,.75),('G4',11.75,.25),('G5',12,1),('E5',13,1),('C5',14,1),
     ('B4',15,1),('A4',16,2),('F5',17,.75),('F5',17.75,.25),('E5',18,1),('C5',19,1),('D5',20,1),('C5',21,3)]
HB=['C','G','G','C','C','F',('C','G7'),'C']
def waltz(start,prog,vel=0.5,style='waltz'):
    for k,ch in enumerate(prog):
        b=start+k
        if isinstance(ch,tuple): parts=[(ch[0],0,2),(ch[1],2,1)]
        else: parts=[(ch,0,3)]
        for c,o,d in parts:
            n=[m(x) for x in CH[c]]
            add(bass(n[0],d*B*0.95,vel),bt(b,o),-0.1)
            if style=='waltz':
                for q in range(int(o)+ (1 if o==0 else 0), int(o+d)):
                    for x in n[2:5]: add(piano(x,B*0.6,vel*0.28),bt(b,q),0.15)
            elif style=='arp':
                seq=[n[1],n[2],n[3],n[4],n[3],n[2]]
                for q in range(int(d*2)):
                    add(piano(seq[q%6]+12,B*0.5,vel*0.3),bt(b,o+q*0.5),0.25 if q%2 else -0.2)
            add(pad(n[1:5],d*B,vel*0.9),bt(b,o))
def melody(start,inst,vel,oct=0,pan=0.0,last=3):
    for nt,beat,d in MEL:
        t=bt(start,beat); dd=d*B if beat<21 else last*B
        if inst=='mbox': add(mbox(m(nt)+oct,vel),t,pan)
        else:
            add(piano(m(nt)+oct,dd,vel),t,pan)
# Intro bars 0-3: arpeggios C Am F G
waltz(0,['C','Am','F','G'],0.38,'arp')
for k,nt in enumerate(['E6','C6','A5','B5']): add(bell(m(nt),0.5),bt(k))
# Verse1 bars 4-11: music box melody, soft arps
melody(4,'mbox',0.55,12,0.1)
waltz(4,HB,0.32,'arp')
# Verse2 bars 12-19: piano melody, waltz accomp
melody(12,'piano',0.62,0,0.05)
waltz(12,HB,0.45,'waltz')
# Interlude bars 20-27 original progression with countermelody
IP=['C','GB','Am','EmG','F','CE','Dm7','G7']
waltz(20,IP,0.42,'arp')
CM=[('E5',0,3),('D5',3,3),('C5',6,2),('B4',8,1),('B4',9,3),('A4',12,2),('C5',14,1),('G5',15,3),('F5',18,1.5),('E5',19.5,1.5),('D5',21,3)]
for nt,b_,d in CM: add(piano(m(nt),d*B,0.5),bt(20,b_),-0.05)
for k in range(8): add(bell(m(['G6','D6','E6','B5','C6','G5','A5','B5'][k]),0.35),bt(20+k,0),0.4)
# Verse3 bars 28-35: full, octave melody + music box doubling
melody(28,'piano',0.6,0,0.0,last=6)
melody(28,'piano',0.3,12,0.2,last=6)
melody(28,'mbox',0.25,24,-0.3)
waltz(28,HB[:7],0.5,'waltz')
# Outro bars 35-38: held C with sparkle
n=[m(x) for x in CH['C']]
add(bass(n[0],BAR*4,0.5),bt(35)); add(pad(n[1:5],BAR*4,0.5),bt(35))
for q,nt in enumerate(['C5','E5','G5','C6','E6','G6','C7']): add(bell(m(nt),0.4),bt(35,q*0.5+1),(q-3)/5)
add(piano(m('C4'),BAR*3,0.4),bt(36)); add(piano(m('E4'),BAR*3,0.35),bt(36)); add(piano(m('G4'),BAR*3,0.35),bt(36)); add(piano(m('C5'),BAR*3,0.4),bt(36))
# reverb (deterministic noise IR)
irn=int(2.4*SR); ti=np.arange(irn)/SR
def ir(seed):
    r=np.random.default_rng(seed).standard_normal(irn)*np.exp(-ti/0.55)
    r[:int(0.02*SR)]=0; return r/np.sqrt((r**2).sum())
def conv(x,h):
    n=len(x)+len(h); F=1<<(n-1).bit_length()
    return np.fft.irfft(np.fft.rfft(x,F)*np.fft.rfft(h,F),F)[:len(x)]
WL=L+0.28*conv(L,ir(1)); WR=R+0.28*conv(R,ir(2))
# fades & normalize
fo=int(3.5*SR); WL[-fo:]*=np.linspace(1,0,fo)**1.5; WR[-fo:]*=np.linspace(1,0,fo)**1.5
fi=int(0.05*SR); WL[:fi]*=np.linspace(0,1,fi); WR[:fi]*=np.linspace(0,1,fi)
pk=max(abs(WL).max(),abs(WR).max()); WL*=0.85/pk; WR*=0.85/pk
st=np.stack([WL,WR],1); st=np.tanh(st*1.1)/np.tanh(1.1)
with wave.open(sys.argv[1],'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st*32767).astype('<i2').tobytes())
print("len",T,"bar",BAR)
