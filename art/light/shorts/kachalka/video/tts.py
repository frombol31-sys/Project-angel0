import json, subprocess, sys, os
d = sys.argv[1]
lines = json.load(open(f"{d}/lines.json"))
t = 0.6; tl = []
for i,(k,txt) in enumerate(lines):
    w = f"{d}/audio/{i:02d}.wav"
    subprocess.run(["RHVoice-test","-p","aleksandr-hq","-r","118","-o",w], input=txt.encode(), check=True)
    dur = float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",w]))
    gap = {"idea":0.9,"crank":0.8,"cw2":0.6,"cycle":0.8,"intro":0.6,"final":3.0}.get(k,0.45)
    tl.append(dict(key=k,text=txt,start=round(t,3),dur=round(dur,3),wav=w))
    t += dur + gap
json.dump(dict(total=round(t,3),beats=tl), open(f"{d}/timeline.json","w"), ensure_ascii=False, indent=1)
print(round(t,2))
