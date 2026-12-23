"""Build a local cache from the versioned SPL data archive. Noncommercial research."""
import zipfile, json, hashlib, csv, sys
from pathlib import Path
import numpy as np
commit='d510cc472f80efa867def667f6b3d806085cc94d'
joints=['SHOULDER','ELBOW','WRIST','HIP','KNEE','ANKLE','FIRST_FINGER_DISTAL','SECOND_FINGER_DISTAL','THIRD_FINGER_DISTAL','FOURTH_FINGER_DISTAL','FIFTH_FINGER_DISTAL']
if __name__=='__main__':
 with zipfile.ZipFile(sys.argv[1] if len(sys.argv)>1 else 'spl.zip') as z:
  assert z.comment.decode()==commit,z.comment
  files=sorted(n for n in z.namelist() if '/basketball/freethrow/data/' in n and n.endswith('.json'))
  assert len(files)==583
  v=[];meta=[]
  for n in files:
   content=z.read(n); d=json.loads(content); frames=d['tracking']; rate=d['sampling_rate']
   assert len(frames)==240 and max(abs(i/rate-f['time']/1000) for i,f in enumerate(frames))<.002
   if n.endswith('2025-12-18/P0001/BB_FT_P0001_T0001.json'):
    heads=[{k:t['data']['player'][k] for k in ['NOSE','LEFT_EAR','RIGHT_EAR','NECK','LEFT_BIG_TOE','RIGHT_BIG_TOE']} for t in frames]
    Path('heads.json').write_text(json.dumps(heads))
   keys=[h+'_'+j for h in ['LEFT','RIGHT'] for j in joints]
   v.append([[f['data']['ball']]+[f['data']['player'][k] for k in keys] for f in frames])
   meta.append([d['trial_date'],d['participant_id'],d['trial_id'],rate,d['result'],n.split('/',1)[1],hashlib.sha256(content).hexdigest()])
  with open('manifest.csv','w',newline='',encoding='utf8') as f:
   wr=csv.writer(f);wr.writerow(['date','player','trial','hz','result','path','sha256']);wr.writerows(meta)
  np.save('cache.npy',np.asarray(v,dtype=float)*0.3048)
  print('Trials',len(v),'shape',np.shape(v))
  Path('SPL_LICENSE.txt').write_bytes(z.read(next(n for n in z.namelist() if n.endswith('/LICENSE') and n.count('/')==1)))
