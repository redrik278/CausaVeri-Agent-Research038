"""Loopback-only HTTP API for CausaVeri's non-robot, approval-gated mission cockpit."""
from __future__ import annotations
import json,sys,urllib.parse
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from .orchestrator import MissionControl
from agentstudio.core import diagnose,inspect_claims
from agentstudio.server import qwen_status,qwen_propose,_read_trace,_handoff
from .photo_world import qwen_scene_map
from .photo_navigation import PhotoNavigation, InvalidPhotoPlan

STATIC=Path(__file__).resolve().parents[1]/'static'
MAX_REQUEST=8*1024*1024

class RequestError(ValueError):pass

def make_cockpit_server(evidence,host='127.0.0.1',port=18789,qwen_manager=None):
 if host!='127.0.0.1':raise ValueError('The cockpit must bind only to 127.0.0.1')
 control=MissionControl(evidence)
 photo_nav=PhotoNavigation()
 def qwen_info():
  return qwen_manager.status() if qwen_manager is not None else qwen_status()
 class Handler(BaseHTTPRequestHandler):
  server_version='CausaVeriCockpit/0.4.7'
  def log_message(self,fmt,*args):sys.stderr.write('[COCKPIT] '+fmt%args+'\n')
  def _send(self,status,data,mime='application/json; charset=utf-8'):
   raw=json.dumps(data,ensure_ascii=False).encode('utf8') if mime.startswith('application/json') else data
   self.send_response(status)
   headers={'Content-Type':mime,'Content-Length':str(len(raw)),'X-Content-Type-Options':'nosniff',
            'Cache-Control':'no-store','Referrer-Policy':'no-referrer','X-Frame-Options':'DENY',
            'Cross-Origin-Resource-Policy':'same-origin',
            'Content-Security-Policy':"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data: blob:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"}
   for k,v in headers.items():self.send_header(k,v)
   self.end_headers()
   try:self.wfile.write(raw)
   except (BrokenPipeError,ConnectionResetError):pass
  def _error(self,ex,status=400):self._send(status,{'error':str(ex)[:250]})
  def _jsonbody(self):
   origin=self.headers.get('Origin')
   if origin and origin not in ('http://127.0.0.1:'+str(self.server.server_port),):
    raise RequestError('Cross-origin requests are not authorized')
   if not self.headers.get('Content-Type','').startswith('application/json'):
    raise RequestError('JSON content-type required')
   try:n=int(self.headers.get('Content-Length','0'))
   except ValueError:raise RequestError('Invalid content-length')
   if not 0<n<=MAX_REQUEST:raise RequestError('Request body missing or too large')
   try:body=json.loads(self.rfile.read(n))
   except (ValueError,UnicodeDecodeError):raise RequestError('Invalid JSON body')
   if not isinstance(body,dict):raise RequestError('Object body required')
   return body
  def do_GET(self):
   parsed=urllib.parse.urlsplit(self.path)
   if parsed.path in ('/','/index.html','/app.js','/app.css'):
    name={'/':'index.html','/index.html':'index.html','/app.js':'app.js','/app.css':'app.css'}[parsed.path]
    kind={'index.html':'text/html; charset=utf-8','app.js':'application/javascript; charset=utf-8','app.css':'text/css; charset=utf-8'}[name]
    return self._send(200,(STATIC/name).read_bytes(),kind)
   if parsed.path=='/api/health':return self._send(200,{'application':'CausaVeri Mission Cockpit','ready':True,'version':'048','simulation':True,'frozen_run':evidence.status['run_id'],'qwen_ready':qwen_info()['connected'],'qwen_state':qwen_info().get('state','external')})
   if parsed.path=='/api/state':
    state=control.snapshot();state['integration']['qwen']={**qwen_info(),'label':'Qwen3-VL application-managed vision model'}
    return self._send(200,state)
   if parsed.path=='/api/qwen/status':return self._send(200,qwen_info())
   if parsed.path=='/api/photo/navigation/state':return self._send(200,photo_nav.snapshot())
   if parsed.path=='/api/summary':return self._send(200,{'source':'frozen Research 038','data':evidence.summary()})
   if parsed.path=='/api/visual/rows':return self._send(200,{'rows':evidence.visual})
   if parsed.path=='/api/visual/trace':
    q=urllib.parse.parse_qs(parsed.query)
    try:return self._send(200,_read_trace(evidence,q.get('controller',[''])[0],q.get('env',[''])[0],q.get('seed',[''])[0]))
    except (IndexError,ValueError,FileNotFoundError) as ex:return self._error(ex)
   return self._error('Endpoint not found',404)
  def do_POST(self):
   path=urllib.parse.urlsplit(self.path).path
   try:
    body=self._jsonbody()
    if path=='/api/mission/plan':result=control.plan(body.get('mission',''))
    elif path=='/api/mission/approve':result=control.approve(body.get('token'),body.get('confirmed'))
    elif path=='/api/mission/batch':result=control.run_batch(body.get('token'),body.get('max_steps'),body.get('confirmed'))
    elif path=='/api/mission/reset':result=control.reset(body.get('confirmed'))
    elif path=='/api/mission/stop':result=control.stop()
    elif path=='/api/mission/manual':result=control.manual(body.get('action'),body.get('confirmed'))
    elif path=='/api/qwen/propose':
     if qwen_manager is not None and not qwen_manager.status()['connected']:
      raise ConnectionError('Automatic Qwen startup: '+qwen_manager.status()['detail'])
     q=qwen_propose(body)
     parsed=q['suggestion']
     if parsed.get('valid') and body.get('review_only') is not True:
      p=control.propose_external(parsed['action'],parsed['reason'],'Qwen3-VL')
      result={'qwen':q,'proposal':p,'notice':'Requires explicit human approval; only demo simulator can execute.'}
     else:result={'qwen':q,'proposal':None,'notice':'Image review only or invalid model action; no simulator execution available.'}
    elif path=='/api/photo/world-model':
     if qwen_manager is not None and not qwen_manager.status()['connected']:
      raise ConnectionError('Automatic Qwen startup: '+qwen_manager.status()['detail'])
     result=qwen_scene_map(body)
     result['scene_token']=photo_nav.set_scene(result['scene'])
    elif path=='/api/photo/navigation/plan':
     result=photo_nav.plan(body.get('scene_token'),body.get('start'),body.get('target_id'),body.get('target_point'),body.get('waypoints'))
    elif path=='/api/photo/navigation/step':
     result=photo_nav.step(body.get('token'),body.get('confirmed'))
    elif path=='/api/photo/navigation/batch':
     result=photo_nav.batch(body.get('token'),body.get('confirmed'),body.get('max_steps'))
    elif path=='/api/photo/navigation/reset':
     result=photo_nav.reset()
    elif path=='/api/diagnose':result=diagnose(evidence,body.get('observations',[]))
    elif path=='/api/evidence/ask':result=inspect_claims(evidence,body.get('question',''))
    elif path=='/api/replay':result=evidence.replay_trial(body.get('family'),body.get('wait'),body.get('index',0))
    elif path=='/api/handoff':result={'markdown':_handoff(evidence,body),'source':'frozen evidence + operator notes'}
    else:return self._error('Endpoint not found',404)
    return self._send(200,result)
   except (ValueError,TypeError,KeyError) as ex:return self._error(ex,400)
   except ConnectionError as ex:return self._error(ex,503)
   except Exception as ex:
    self.log_message('Internal exception: %s',repr(ex))
    return self._error('Internal cockpit error. See the local server log.',500)
 server=ThreadingHTTPServer((host,port),Handler)
 server.control=control
 server.photo_navigation=photo_nav
 return server
