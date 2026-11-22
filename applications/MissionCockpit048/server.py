"""One-process local Cockpit with supervised Qwen3-VL lifecycle."""
from pathlib import Path
import argparse
import threading
import time
from agentstudio.core import FrozenEvidence
from cockpit.web import make_cockpit_server
from cockpit.qwen_manager import ManagedQwen

def start_stop_watcher(server,flag):
    """Cooperative shutdown so the owned Qwen subprocess is terminated cleanly."""
    def watch():
        while True:
            if flag.exists():
                try:flag.unlink()
                except OSError:pass
                server.shutdown()
                return
            if getattr(server,'_BaseServer__is_shut_down',None) is not None and getattr(server,'_BaseServer__is_shut_down').is_set():
                return
            time.sleep(0.7)
    thread=threading.Thread(target=watch,name='CausaVeri-Stop-Watcher',daemon=True)
    thread.start()
    return thread

def main():
    parser=argparse.ArgumentParser(description='CausaVeri 048: simulator + automatically managed local Qwen3-VL')
    parser.add_argument('--port',type=int,default=18792)
    parser.add_argument('--project-dir',required=True)
    parser.add_argument('--evidence',default=str(Path(__file__).resolve().parent/'evidence'/'Research038-Final-Results.zip'))
    args=parser.parse_args()
    if not 1025<=args.port<=65535:parser.error('Port must be 1025..65535')
    app=Path(__file__).resolve().parent
    ev=FrozenEvidence(args.evidence)
    qwen=ManagedQwen(args.project_dir,app/'logs')
    qwen.start()
    try:
        server=make_cockpit_server(ev,'127.0.0.1',args.port,qwen_manager=qwen)
    except BaseException:
        qwen.stop()
        raise
    stop_file=app/'cockpit.stop.request'
    try:stop_file.unlink(missing_ok=True)
    except OSError:pass
    start_stop_watcher(server,stop_file)
    print('[COCKPIT048] Frozen Research 038 verified:',ev.checks['checked'],'files',flush=True)
    print(f'[COCKPIT048] Open http://127.0.0.1:{args.port}/',flush=True)
    print('[COCKPIT048] Qwen3-VL automatically started/monitored at 127.0.0.1:18888.',flush=True)
    print('[COCKPIT048] Software simulator only; no ROS or physical robot.',flush=True)
    try:server.serve_forever(poll_interval=.5)
    except KeyboardInterrupt:pass
    finally:
        server.server_close()
        qwen.stop()
        print('[COCKPIT048] Server and owned Qwen model stopped.',flush=True)

if __name__=='__main__':main()
