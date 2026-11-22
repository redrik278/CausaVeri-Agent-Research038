"""Read-only provenance and closed-set intervention assistance.

This application does not execute new scientific experiments and does not
identify an unrestricted structural causal model. All probability tables are
conditioned on the developer-designed Research 038 test mechanisms.
"""
from __future__ import annotations
import csv,hashlib,io,json,math,re,statistics,zipfile
from pathlib import Path

FAMILIES=('cooldown_hazard','cross_probe','pulse_hold','two_cause')
WAITS=(0,4,8)
EXPLANATIONS={
 'cooldown_hazard':'A retry can open after sufficient waiting following an initial failed probe.',
 'cross_probe':'This selected wait-only intervention does not activate the separate cross-gate condition.',
 'pulse_hold':'Opening depends on a timing window; waiting longer is not necessarily better.',
 'two_cause':'A wait-only probe is insufficient when another cause or prerequisite is required.'}

class FrozenEvidence:
 def __init__(self,archive):
  self.archive=Path(archive)
  if not self.archive.is_file():raise FileNotFoundError(f'Frozen Research 038 archive missing: {self.archive}')
  self.zip=zipfile.ZipFile(self.archive)
  self.members={}
  for original in self.zip.namelist():
   p=original.replace('\\','/').replace('//','/')
   if p.endswith('/'):continue
   parts=p.split('/',1)
   if len(parts)!=2 or not parts[0].startswith('research038-'):continue
   rel=parts[1]
   if '..' in Path(rel).parts or rel in self.members:raise ValueError('Unexpected duplicate or traversal path in evidence ZIP')
   self.members[rel]=original
  self.manifest=self.json('REPRODUCIBILITY038.json')
  self.checks=self.verify()
  if self.checks['failed']:raise ValueError('Frozen evidence integrity failure: '+', '.join(self.checks['failed'][:5]))
  self.status=self.json('MASTER038_STATUS.json')
  if not self.status.get('experiment_freeze_requested'):raise ValueError('Research 038 freeze status missing')
  self.claims=self.csv('CLAIM_MATRIX038.csv')
  self.interventions=self.csv('causal/INTERVENTION_FINGERPRINTS038.csv')
  self.native=self.csv('native/NATIVE038_EPISODES.csv')
  self.visual=self.csv('visual/VISUAL038_EPISODES.csv')
  self.rates={family:{} for family in FAMILIES}
  self.counts={family:{} for family in FAMILIES}
  for family in FAMILIES:
   for wait in WAITS:
    rows=[r for r in self.interventions if r['mechanism']==family and int(r['delay_steps'])==wait]
    if not rows:raise ValueError('Missing intervention fingerprint '+family+':'+str(wait))
    successes=sum(int(r['second_probe_opened']) for r in rows)
    self.rates[family][wait]=successes/len(rows)
    self.counts[family][wait]=(successes,len(rows))
 def raw(self,relative):
  if relative not in self.members:raise FileNotFoundError('No frozen artifact: '+relative)
  return self.zip.read(self.members[relative])
 def json(self,path):return json.loads(self.raw(path).decode('utf-8-sig'))
 def csv(self,path):return list(csv.DictReader(io.StringIO(self.raw(path).decode('utf-8-sig'))))
 def verify(self):
  failures=[];records=self.manifest.get('file_hashes',[])
  for item in records:
   rel=item['path']
   try:data=self.raw(rel)
   except (KeyError,FileNotFoundError):failures.append(rel+': missing');continue
   if len(data)!=int(item['bytes']) or hashlib.sha256(data).hexdigest()!=item['sha256']:
    failures.append(rel+': mismatch')
  if len(records)!=int(self.manifest.get('file_count',-1)):failures.append('manifest count mismatch')
  return {'checked':len(records),'failed':failures,'verified':not failures,
          'archive_sha256':hashlib.sha256(self.archive.read_bytes()).hexdigest()}
 def summary(self):
  policies=sorted({r['policy'] for r in self.native})
  native={}
  for policy in policies:
   rows=[r for r in self.native if r['policy']==policy]
   native[policy]={'episodes':len(rows),'successes':sum(int(r['success']) for r in rows),
                   'mean_actions':round(statistics.mean(int(r['steps']) for r in rows),3)}
  visual={}
  for policy in sorted({r['controller'] for r in self.visual}):
   rows=[r for r in self.visual if r['controller']==policy]
   visual[policy]={'episodes':len(rows),'successes':sum(int(r['success']) for r in rows)}
  return {'run_id':self.status['run_id'],'execution_complete':self.status['execution_complete'],
          'scientific_verdict':self.status['scientific_verdict'],
          'native':native,'visual':visual,'claims':self.claims,
          'verified_files':self.checks['checked'],'freeze':True,
          'studies':{'intervention_trials':len(self.interventions),'native_episodes':len(self.native)},
          'limitations':['Custom developer-designed mechanisms','Known-map native planner',
                         'No external-camera evaluation','No matched published PPO baseline',
                         'No formal unknown-SCM identification']}
 def replay_trial(self,family,wait,index):
  if family not in FAMILIES or wait not in WAITS or type(index)!=int or not 0<=index<25:
   raise ValueError('Select a valid archived family, delay and trial index (0–24)')
  rows=[r for r in self.interventions if r['mechanism']==family and int(r['delay_steps'])==wait]
  return {'source':'causal/INTERVENTION_FINGERPRINTS038.csv','family_for_demonstration':family,
          'wait':wait,'index':index,'seed':rows[index]['seed'],'opened':bool(int(rows[index]['second_probe_opened'])),
          'explanation':'Replaying one frozen archived outcome; no new environment step was performed.'}

def validate_observations(observations):
 if not isinstance(observations,list) or len(observations)>40:raise ValueError('Observations must be a list of at most 40')
 for r in observations:
  if not isinstance(r,dict) or type(r.get('wait'))!=int or r['wait'] not in WAITS or type(r.get('opened'))!=bool:
   raise ValueError('Each observation needs a wait of 0, 4, or 8 and a Boolean opened value')
 return observations

def _entropy(values):return -sum(v*math.log2(v) for v in values if v>0)
def _posterior(ev,observations):
 logp={f:-math.log(len(FAMILIES)) for f in FAMILIES}
 for ob in observations:
  for f in FAMILIES:
   successes,n=ev.counts[f][ob['wait']]
   # Jeffreys smoothing; deterministic observed tables are not assumed infallible.
   p=(successes+.5)/(n+1)
   logp[f]+=math.log(p if ob['opened'] else 1-p)
 x=max(logp.values());den=sum(math.exp(v-x) for v in logp.values())
 return {f:math.exp(logp[f]-x)/den for f in FAMILIES}

def diagnose(ev,observations):
 obs=validate_observations(observations)
 current=_posterior(ev,obs);h=_entropy(current.values())
 actions=[]
 for wait in WAITS:
  p_open=sum(current[f]*(ev.counts[f][wait][0]+.5)/(ev.counts[f][wait][1]+1) for f in FAMILIES)
  h_open=_entropy(_posterior(ev,obs+[{'wait':wait,'opened':True}]).values())
  h_closed=_entropy(_posterior(ev,obs+[{'wait':wait,'opened':False}]).values())
  gain=max(0,h-p_open*h_open-(1-p_open)*h_closed)
  actions.append({'wait':wait,'expected_information_gain_bits':round(gain,5),
                  'predicted_open_probability':round(p_open,4)})
 # Expected information gain is informational only and does not optimize task time.
 next_action=max(actions,key=lambda a:(a['expected_information_gain_bits'],-a['wait']))
 ordered=sorted(current.items(),key=lambda x:-x[1])
 return {'posterior':{k:round(v,6) for k,v in current.items()},
         'ranked':[{'mechanism':f,'probability':round(p,6),'explanation':EXPLANATIONS[f]} for f,p in ordered],
         'top_mechanism':ordered[0][0],'entropy_bits':round(h,5),
         'next_probe':next_action,'probes':actions,'observation_count':len(obs),
         'source':'causal/INTERVENTION_FINGERPRINTS038.csv',
         'identification_level':'closed_set_diagnostic_only',
         'warning':'Illustrative likelihoods fitted to frozen developer-designed mechanisms. No unknown-SCM identification or real-world validation.'}

def inspect_claims(ev,query):
 if not isinstance(query,str) or len(query)>400:raise ValueError('Query must be short text')
 tokens=set(re.findall(r'[a-z0-9]+',query.lower()))-{'is','the','how','what','can','we','in','a','and','of','on','are','our','does'}
 scored=[]
 for row in ev.claims:
  blob=' '.join(row.values()).lower()
  score=sum(3 if token in row['claim'].lower() else 1 for token in tokens if token in blob)
  scored.append((score,row))
 scored.sort(key=lambda x:-x[0])
 chosen=[r for score,r in scored if score>0][:5] if tokens else [r for _,r in scored][:5]
 if not chosen:chosen=[r for _,r in scored][:3]
 matches=[{'claim':r['claim'],'state':r['state'],'limitations':r['limitations'],
           'source':r['evidence']} for r in chosen]
 return {'query':query,'matches':matches,'verdict':ev.status['scientific_verdict'],
         'response':'These are direct entries from the frozen Research 038 claim matrix. The source paths identify local archived records; limitations are part of the result.',
         'source':'CLAIM_MATRIX038.csv'}

def parse_qwen_reply(raw):
 if not isinstance(raw,str):return {'action':None,'reason':'Model returned no text','valid':False}
 try:
  obj=json.loads(raw)
 except (ValueError,TypeError):
  match=re.search(r'\{[^{}]{0,2000}\}',raw,re.S)
  try:obj=json.loads(match.group()) if match else None
  except (ValueError,TypeError):obj=None
 if not isinstance(obj,dict) or type(obj.get('action'))!=int or not 0<=obj['action']<=6:
  return {'action':None,'reason':'No valid action (integer 0–6) found; no action approved','valid':False}
 return {'action':obj['action'],'reason':str(obj.get('reason',''))[:320],'valid':True}

ACTIONS={0:'Turn left',1:'Turn right',2:'Move forward',3:'Pick up',4:'Drop',5:'Toggle / interact',6:'Done'}
