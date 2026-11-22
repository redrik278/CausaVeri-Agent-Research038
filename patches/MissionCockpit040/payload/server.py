from pathlib import Path
import argparse
from agentstudio.core import FrozenEvidence
from cockpit.web import make_cockpit_server

def main():
 parser=argparse.ArgumentParser(description='CausaVeri 040 - local simulation + frozen-evidence mission cockpit')
 parser.add_argument('--port',type=int,default=18789)
 parser.add_argument('--evidence',default=str(Path(__file__).resolve().parent/'evidence'/'Research038-Final-Results.zip'))
 args=parser.parse_args()
 if not 1025<=args.port<=65535:parser.error('Port must be 1025..65535')
 ev=FrozenEvidence(args.evidence)
 server=make_cockpit_server(ev,'127.0.0.1',args.port)
 print('[COCKPIT040] Frozen evidence verified:',ev.checks['checked'],'files',flush=True)
 print(f'[COCKPIT040] Open http://127.0.0.1:{args.port}/',flush=True)
 print('[COCKPIT040] SIMULATED arena only. No physical robot or ROS bridge.',flush=True)
 try:server.serve_forever()
 except KeyboardInterrupt:pass
 finally:server.server_close()

if __name__=='__main__':main()
