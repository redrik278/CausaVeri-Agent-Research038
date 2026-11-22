"""Loopback-only browser server for three auditable agentic workflows.

No simulator actions, robots, files from the frozen run or remote networks are
modified. Optional Qwen uses an existing local OpenAI-compatible llama.cpp API.
"""
from __future__ import annotations
import argparse,base64,json,mimetypes,os,re,sys,time,urllib.error,urllib.parse,urllib.request
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from .core import FrozenEvidence,diagnose,inspect_claims,ACTIONS,parse_qwen_reply

STATIC=Path(__file__).resolve().parents[1]/'static'
QWEN_BASE='http://127.0.0.1:18888'
MAX_BODY=8*1024*1024

def qwen_status():
 try:
  with urllib.request.urlopen(QWEN_BASE+'/v1/models',timeout=1.3) as res:
   payload=json.loads(res.read(300000))
  models=payload.get('data',[])
  model=str(models[0].get('id','')) if models else ''
  return {'connected':bool(model),'model':model,'endpoint':QWEN_BASE+'/v1/chat/completions'}
 except Exception:return {'connected':False,'model':None,'endpoint':QWEN_BASE+'/v1/chat/completions'}

def qwen_propose(body):
 image=body.get('image_base64'); mission=body.get('mission','')
 if not isinstance(mission,str) or not 0<len(mission)<=500:raise ValueError('Enter a mission (1–500 characters)')
 if not isinstance(image,str) or len(image)>7*1024*1024:raise ValueError('Choose an image up to 5 MB')
 try:data=base64.b64decode(image,validate=True)
 except Exception:raise ValueError('Invalid base64 image')
 if len(data)>5*1024*1024 or len(data)<12:raise ValueError('Choose an image up to 5 MB')
 if data.startswith(b'\x89PNG\r\n\x1a\n'):mime='image/png'
 elif data.startswith(b'\xff\xd8\xff'):mime='image/jpeg'
 elif data.startswith(b'RIFF') and data[8:12]==b'WEBP':mime='image/webp'
 else:raise ValueError('Only PNG, JPEG and WebP images are supported')
 history=body.get('history',[])
 if not isinstance(history,list) or len(history)>12:raise ValueError('Up to 12 recent approved actions allowed')
 for row in history:
  if not isinstance(row,dict) or type(row.get('action'))!=int or row['action'] not in ACTIONS:
   raise ValueError('Invalid approved action history')
 status=qwen_status()
 if not status['connected']:raise ConnectionError('Local Qwen server is unavailable at 127.0.0.1:18888; use frozen replay instead')
 prompt=('You are a cautious RGB navigation copilot. See ONLY this RGB view, mission and approved action history. '
         'Do not assume a symbolic map, pose, walls you cannot see, or unobserved events. '
         'Actions: 0 turn left, 1 turn right, 2 move forward, 3 pickup, 4 drop, 5 toggle/interact, 6 done. '
         'Recommend ONE action. Reply as strict JSON {"action": 0, "reason": "short visual rationale"}. '
         'The human must approve actions; do not claim that any action has been executed.\n'
         'Mission: '+mission+'\nApproved history: '+json.dumps(history,ensure_ascii=False))
 payload={'model':status['model'],'stream':False,'temperature':0,
          'max_tokens':160,'messages':[{'role':'user','content':[
           {'type':'text','text':prompt},
           {'type':'image_url','image_url':{'url':'data:'+mime+';base64,'+image}}]}]}
 req=urllib.request.Request(QWEN_BASE+'/v1/chat/completions',data=json.dumps(payload).encode(),
                            headers={'Content-Type':'application/json'},method='POST')
 try:
  with urllib.request.urlopen(req,timeout=90) as response:result=json.loads(response.read(300000))
 except urllib.error.HTTPError as exc:
  raise ConnectionError('Local Qwen API returned HTTP '+str(exc.code))
 except (urllib.error.URLError,TimeoutError) as exc:
  raise ConnectionError('Local Qwen request failed: '+str(exc)[:120])
 choices=result.get('choices',[])
 content=choices[0].get('message',{}).get('content','') if choices else ''
 if isinstance(content,list):content=' '.join(str(i.get('text','')) for i in content if isinstance(i,dict))
 parsed=parse_qwen_reply(content)
 return {'suggestion':parsed,'action_name':ACTIONS.get(parsed['action'],'No valid action'),
         'attribution':'qwen_proposed_not_executed','approved':False,
         'model':status['model'],'api':'localhost_only',
         'notice':'An action suggestion only. Review the actual image and approve manually; no environment action is executed.'}

def _read_trace(ev,controller,env,seed):
 rows=[r for r in ev.visual if r['controller']==controller and r['env']==env and r['seed']==str(seed)]
 if not rows:raise ValueError('Choose an available archived trajectory')
 r=rows[0]
 stem=('qwen_guard' if controller=='qwen_rgb_with_guard' else 'qwen_raw')
 task_index=['BabyAI-GoToRedBallGrey-v0','BabyAI-Unlock-v0','BabyAI-GoToDoor-v0'].index(env)
 path=f'visual/traces/{task_index}_{seed}_{stem}/TRACE037.json'
 trace=ev.json(path)
 return {'row':r,'trajectory':trace.get('trajectory',[])[:110],'source':path,
         'notice':'Frozen Research 038 trajectory replay. No new model request or simulator step.'}

def _handoff(ev,body):
 obs=body.get('observations',[]);diagnosis=diagnose(ev,obs)
 approved=body.get('approved_actions',[])
 if not isinstance(approved,list) or len(approved)>100:raise ValueError('Approved action notes exceed limit')
 for a in approved:
  if type(a.get('action'))!=int or a['action'] not in ACTIONS:raise ValueError('Invalid approved action')
 question=body.get('question','')
 if not isinstance(question,str):question=''
 evidence=inspect_claims(ev,question[:400])
 lines=['# CausaVeri Agent Studio — Three-use-case handoff','',
        'Product demonstration record; **not** new scientific validation or a manuscript.','',
        f'- Frozen run: `{ev.status["run_id"]}`',
        f'- Scientific verdict: `{ev.status["scientific_verdict"]}`',
        f'- Verified SHA-256 manifest entries: {ev.checks["checked"]}',
        f'- Evidence ZIP SHA-256: `{ev.checks["archive_sha256"]}`','',
        '## 1. Mechanism Detective','',
        f'- Operator-recorded intervention observations: {len(obs)}',
        f'- Highest closed-set hypothesis: `{diagnosis["top_mechanism"]}`',
        f'- Suggested next *information-only* wait: {diagnosis["next_probe"]["wait"]} steps',
        '- Evidence: `causal/INTERVENTION_FINGERPRINTS038.csv`',
        '- Caveat: developer-designed closed set, not unknown SCM discovery.','',
        '## 2. Visual Navigation Copilot','',
        f'- Human-approved proposed actions (not executed by this app): {len(approved)}']
 for i, a in enumerate(approved[:20],1):
  lines.append(f'  {i}. {ACTIONS[a["action"]]} (action {a["action"]})')
 lines.extend(['- Caveat: these notes do not prove navigation performance or Qwen causality.','',
              '## 3. Evidence Steward','',
              f'- Question: {question[:200] or "No question entered"}',
              '- Matching frozen claims:'])
 for x in evidence['matches']:
  lines.append(f'  - {x["claim"]}: **{x["state"]}**. Source: `{x["source"]}`. Limitation: {x["limitations"]}')
 lines.extend(['','## Submission boundary','',
               'External-camera generalization, published PPO parity and formal unknown-SCM discovery remain unestablished.',
               'The three workflows are product demonstrations conducted after evidence freeze, not additional research trials.',''])
 return '\n'.join(lines)

def make_server(ev,host='127.0.0.1',port=18787):
 if host!='127.0.0.1':raise ValueError('For safety Agent Studio only binds to the local loopback interface')
 class Handler(BaseHTTPRequestHandler):
  server_version='CausaVeriAgentStudio/0.1'
  def log_message(self,fmt,*args):sys.stderr.write('[STUDIO] '+(fmt%args)+'\n')
  def _write(self,code,payload,content_type='application/json; charset=utf-8'):
   body=(json.dumps(payload,ensure_ascii=False).encode('utf-8') if content_type.startswith('application/json') else payload)
   self.send_response(code)
   for k,v in {'Content-Type':content_type,'Content-Length':str(len(body)),
               'X-Content-Type-Options':'nosniff','Cache-Control':'no-store',
               'Referrer-Policy':'no-referrer','Cross-Origin-Resource-Policy':'same-origin',
               'Content-Security-Policy':"default-src 'self'; img-src 'self' data: blob:; script-src 'self'; style-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"}.items():self.send_header(k,v)
   self.end_headers();self.wfile.write(body)
  def _json(self,value,code=200):self._write(code,value)
  def _error(self,error,code=400):self._json({'error':str(error)},code)
  def do_GET(self):
   path=urllib.parse.urlsplit(self.path)
   if path.path in ('/','/index.html','/app.css','/app.js'):
    filename={'/':'index.html','/index.html':'index.html','/app.css':'app.css','/app.js':'app.js'}[path.path]
    data=(STATIC/filename).read_bytes()
    typ={'index.html':'text/html; charset=utf-8','app.js':'application/javascript; charset=utf-8','app.css':'text/css; charset=utf-8'}[filename]
    return self._write(200,data,typ)
   if path.path=='/api/health':return self._json({'application':'CausaVeri Agent Studio','version':'0.1.0','ready':True,'frozen_run':ev.status['run_id']})
   if path.path=='/api/summary':return self._json(ev.summary())
   if path.path=='/api/qwen/status':return self._json(qwen_status())
   if path.path=='/api/visual/rows':return self._json({'rows':ev.visual,'source':'visual/VISUAL038_EPISODES.csv'})
   if path.path=='/api/visual/trace':
    q=urllib.parse.parse_qs(path.query)
    try:return self._json(_read_trace(ev,q.get('controller',[''])[0],q.get('env',[''])[0],q.get('seed',[''])[0]))
    except (ValueError,FileNotFoundError,IndexError) as ex:return self._error(ex)
   return self._error('Not found',404)
  def do_POST(self):
   if self.path not in ('/api/diagnose','/api/replay','/api/evidence/ask','/api/qwen/propose','/api/handoff'):
    return self._error('Not found',404)
   try:
    size=int(self.headers.get('Content-Length','0'))
    if not 0<size<=MAX_BODY:raise ValueError('Request body missing or too large')
    if 'application/json' not in self.headers.get('Content-Type',''):raise ValueError('JSON required')
    obj=json.loads(self.rfile.read(size))
    if not isinstance(obj,dict):raise ValueError('JSON object required')
    if self.path=='/api/diagnose':return self._json(diagnose(ev,obj.get('observations',[])))
    if self.path=='/api/replay':return self._json(ev.replay_trial(obj.get('family'),obj.get('wait'),obj.get('index')))
    if self.path=='/api/evidence/ask':return self._json(inspect_claims(ev,obj.get('query','')))
    if self.path=='/api/qwen/propose':return self._json(qwen_propose(obj))
    if self.path=='/api/handoff':return self._write(200,_handoff(ev,obj).encode('utf-8'),'text/markdown; charset=utf-8')
   except ConnectionError as ex:return self._error(ex,503)
   except (ValueError,TypeError,KeyError,UnicodeError) as ex:return self._error(ex,400)
   except Exception as ex:
    self.log_message('Internal error %s: %s',type(ex).__name__,ex)
    return self._error('Internal request error; no changes made',500)
 return ThreadingHTTPServer((host,int(port)),Handler)

def main(argv=None):
 p=argparse.ArgumentParser(description='Local-only CausaVeri Agent Studio web UI')
 p.add_argument('--port',type=int,default=18787)
 p.add_argument('--evidence',default=str(Path(__file__).resolve().parents[1]/'evidence'/'Research038-Final-Results.zip'))
 args=p.parse_args(argv)
 ev=FrozenEvidence(args.evidence)
 server=make_server(ev,port=args.port)
 print(f'[AGENT-STUDIO] 3 workflows. Frozen archive verified: {ev.checks["checked"]} files.',flush=True)
 print(f'[AGENT-STUDIO] Open http://127.0.0.1:{args.port}/ in your browser',flush=True)
 print('[AGENT-STUDIO] No research experiments and no automatic environment actions.',flush=True)
 try:server.serve_forever()
 except KeyboardInterrupt:pass
 finally:server.server_close()

if __name__=='__main__':main()
