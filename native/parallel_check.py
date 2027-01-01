from pathlib import Path
import tempfile,subprocess,time
with tempfile.TemporaryDirectory() as d:
 for base,e,k,bits in [(10,5000,99901,40),(2,16507,199499,45),(2,136279841,199499,32)]:
  refs=[]
  for t in (1,2,3):
   path=Path(d)/str((e,t))
   start=time.monotonic()
   for count in (12,bits-12):
    subprocess.check_output(['target/release/milyar1','prp2' if base==2 else 'prp',str(e),str(k),path,str(count),str(t)])
   print(base,e,t,round(time.monotonic()-start,3),flush=True)
   refs.append(path.read_bytes())
  assert refs[0]==refs[1]==refs[2]
  if e<20000:
   n=base**e+k
   assert int(refs[0].split(b':')[2],16)==pow(3,(n-1)>>((n-1).bit_length()-bits),n)
