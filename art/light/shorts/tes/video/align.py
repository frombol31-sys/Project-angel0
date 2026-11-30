import json,subprocess,re,sys
F=sys.argv[1]
out=subprocess.run(['ffmpeg','-i',F,'-af','silencedetect=noise=-38dB:d=0.25','-f','null','-'],capture_output=True,text=True).stderr
ss=[float(x) for x in re.findall(r'silence_start: ([\d.]+)',out)]; se=[float(x) for x in re.findall(r'silence_end: ([\d.]+)',out)]
sil=list(zip(ss,se[len(se)-len(ss):] if len(se)>len(ss) else se))
first=se[0] if se and (not ss or se[0]<ss[0]) else 0.0
dur=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',F]))
end=ss[-1] if ss and ss[-1]>dur-3 and (len(se)<len(ss) or True) else dur
end=max([s for s,e in sil if s>dur-2.5] or [dur])
lines=json.load(open('lines.json'))
w=[len(re.sub(r'[^\wа-яё]','',t,flags=re.I))+3*len(re.findall(r'[.,:!]',t)) for _,t in lines]
tot=sum(w); acc=0; bounds=[]
mids=[((s+e)/2,s,e) for s,e in sil if s>first+.5]
used=set()
for i in range(len(lines)-1):
    acc+=w[i]; est=first+acc/tot*(end-first)
    c=min((m for m in mids if m[0] not in used),key=lambda m:abs(m[0]-est)); used.add(c[0]); bounds.append(c)
beats=[]; st=first
for i,(k,t) in enumerate(lines):
    e=bounds[i][1] if i<len(bounds) else end
    beats.append(dict(key=k,text=t,start=round(st,3),dur=round(e-st,3)))
    if i<len(bounds): st=bounds[i][2]
print(json.dumps([(b['key'],b['start'],b['dur']) for b in beats]))
json.dump(dict(total=round(dur+0.5,3),beats=beats),open('timeline.json','w'),ensure_ascii=False,indent=1)
