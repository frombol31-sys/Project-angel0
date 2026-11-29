# Synthesizes a simple SFX/ambience track (sfx.wav) matching anim.html timing.
import numpy as np, wave
import numpy as _np
K=[[0,0],[2.7,4],[4.95,6],[8.25,8],[10.8,11],[12.35,12.3],[14.65,14.5],[16.15,16],[17.95,17.3],[20.3,19.5],[21.95,21],[23.1,22.5],[24.25,23.4],[26.4,25.5],[29.4,28],[31.8,30.5],[34.2,33],[35.65,34.2],[37.0,35.2],[39.3,36.6],[41.0,38.2],[42.7,39.6],[44.6,41]]
def W(g): return float(_np.interp(g,[b for a,b in K],[a for a,b in K]))
SR=44100; D=K[-1][0]; N=int(SR*D); out=np.zeros(N)
t_all=np.arange(N)/SR
rng=np.random.default_rng(7)
def add(t0,sig,g=1.0):
    i=int(W(t0)*SR); n=min(len(sig),N-i)
    if n>0: out[i:i+n]+=sig[:n]*g
def env(n,a=0.005,r=0.1):
    e=np.ones(n); ai=int(a*SR); ri=int(r*SR)
    if ai: e[:ai]=np.linspace(0,1,ai)
    if ri: e[-ri:]*=np.linspace(1,0,ri)
    return e
def horn(dur=0.22):
    t=np.arange(int(dur*SR))/SR
    s=np.sign(np.sin(2*np.pi*415*t))*0.5+np.sign(np.sin(2*np.pi*523*t))*0.5
    return s*env(len(t),0.01,0.04)*0.35
def thud(dur=0.35,f=70):
    t=np.arange(int(dur*SR))/SR
    return (np.sin(2*np.pi*f*t*np.exp(-t*4))*np.exp(-t*12)+rng.normal(0,1,len(t))*np.exp(-t*30)*0.4)
def whoosh(dur=0.5):
    n=int(dur*SR); s=rng.normal(0,1,n); s=np.convolve(s,np.ones(30)/30,'same')
    return s*np.sin(np.linspace(0,np.pi,n))*1.2
def squeak(dur=0.18):
    t=np.arange(int(dur*SR))/SR; f=900+1200*t/dur
    return np.sin(2*np.pi*np.cumsum(f)/SR)*env(len(t),0.005,0.05)*0.25
# ambience: low drone + slow wobble
out+=0.05*np.sin(2*np.pi*55*t_all)*(0.6+0.4*np.sin(2*np.pi*0.2*t_all))
out+=0.03*np.sin(2*np.pi*82.4*t_all+np.sin(t_all))
# events
add(4.0,whoosh(0.4),0.4)                       # eye opens
add(10.1,horn()); add(10.5,horn())      # jeep rises & honks
add(8.6,thud(0.8,45),0.6)                      # emerges
add(12.35,squeak(),1.0); add(12.4,whoosh(0.6),0.5)  # banana slip
add(14.9,thud(0.5,60),0.9); add(15.6,thud(0.6,50),1.0) # wardrobe falls
add(17.3,whoosh(0.9),0.6); add(17.3,squeak(),0.8)    # slide on banana
add(22.5,np.sin(2*np.pi*880*np.arange(int(0.25*SR))/SR)*env(int(0.25*SR),0.005,0.2)*0.25)  # hint ding
add(28.3,squeak(),0.8); add(28.4,whoosh(0.4),0.4)    # jump peel
for k in range(5): add(30.5+k*0.5,horn())       # chase honks
add(34.1,thud(0.5,90),1.3)                       # door slam
for k in range(4): add(35.2+k*0.35,thud(0.25,110),0.7)  # knocks
add(35.25,horn(0.4),0.5)
fade=np.ones(N); fade[-int(0.4*SR):]=np.linspace(1,0,int(0.4*SR)); out*=fade
out=out/max(1e-9,np.abs(out).max())*0.8
w=wave.open('sfx.wav','wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
w.writeframes((out*32767).astype(np.int16).tobytes()); w.close()
