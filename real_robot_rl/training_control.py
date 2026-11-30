"""Manage a single local PPO training process for the manual UI."""
import json
import os
from pathlib import Path
import signal
import time
import subprocess
import sys
import threading
from datetime import datetime
import torch

ROOT = Path(__file__).resolve().parent
lock = threading.Lock()
process = None
ui_url = "http://127.0.0.1:8767"
output = None
detached_pid = None
state_file = ROOT / 'runs/active_training.json'
if state_file.exists():
    saved = json.loads(state_file.read_text())
    output = Path(saved['output'])
    detached_pid = saved['pid']


def is_running():
    if process is not None:
        return process.poll() is None
    if detached_pid is not None:
        try:
            directory = Path(f'/proc/{detached_pid}')
            arguments = (directory / 'cmdline').read_bytes().split(b'\0')
            return (any(str(ROOT / name).encode() in arguments
                        for name in ['ppo_continuous_action.py', 'train_bc.py', 'evaluate_bc.py'])
                    and (directory / 'cwd').resolve() == ROOT
                    and (directory / 'stat').read_text().split()[2] != 'Z')
        except (FileNotFoundError, PermissionError, ProcessLookupError):
            pass
    return False


def status():
    with lock:
        running = is_running()
        log = ''
        if output is not None and (output / 'training.log').exists():
            log = (output / 'training.log').read_text(errors='replace')[-4000:]
        progress = None
        if output is not None and (output / 'result/progress.json').exists():
            progress = json.loads((output / 'result/progress.json').read_text())
        resume = None
        if output is not None and (output / 'resume.json').exists():
            resume = json.loads((output / 'resume.json').read_text())['checkpoint']
        return dict(resume=resume, progress=progress, running=running, exit_code=process.poll() if process else None,
                    output=str(output) if output else None, log=log)


def latest_checkpoint():
    candidates = sorted((ROOT / 'runs').glob('ppo_cleanrl_*/result/ppo.pt'),
                        key=lambda path: path.stat().st_mtime, reverse=True)
    for path in candidates:
        try:
            data = torch.load(path, map_location='cpu', weights_only=False)
            if data.get('format') == 'cleanrl-resnet18-v1' and data.get('global_step', 0) > 0:
                return path
        except Exception:
            continue
    return None


def command(action):
    global process, output
    with lock:
        if action in ('start', 'start_test', 'pretrain_bc', 'evaluate_bc'):
            if is_running():
                raise ValueError('Training is already running.')
            resume = None
            output = ROOT / 'runs' / ('ppo_cleanrl_' + datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
            output.mkdir()
            config = json.loads((ROOT / 'ppo_config.json').read_text())
            bc_path = ROOT / config['bc_checkpoint']
            if action == 'evaluate_bc':
                bc_path = ROOT / config.get('bc_evaluation_checkpoint', config['bc_checkpoint'])
            if action == 'pretrain_bc':
                arguments = [sys.executable, '-u', str(ROOT / 'train_bc.py'),
                             '--data', str(ROOT / 'data/bc_demonstrations'),
                             '--output', str(bc_path), '--log-dir', str(output / 'result')]
            elif action == 'evaluate_bc':
                if not bc_path.exists():
                    raise ValueError('先に実演から事前学習してください。')
                arguments = [sys.executable, '-u', str(ROOT / 'evaluate_bc.py'),
                             '--checkpoint', str(bc_path), '--output', str(output / 'result')]
            else:
                if not bc_path.exists():
                    raise ValueError('実演を保存し、事前学習してからPPOを開始してください。')
                arguments = [sys.executable, '-u', str(ROOT / 'ppo_continuous_action.py'),
                             '--bc-checkpoint', str(bc_path)]
                if action == 'start_test':
                    arguments.extend(['--num-steps', '4', '--total-timesteps', '4',
                                      '--num-minibatches', '2', '--update-epochs', '1'])
            resume = bc_path if action != 'pretrain_bc' else None
            environment = os.environ.copy()
            environment['ROBOT_UI_URL'] = ui_url
            environment['ROBOT_PPO_OUTPUT'] = str(output / 'result')
            (output / 'resume.json').write_text(json.dumps({'checkpoint': str(resume) if resume else None}))
            with (output / 'training.log').open('wb') as log:
                process = subprocess.Popen(
                    arguments,
                    cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, env=environment,
                    start_new_session=True)
            if action == 'start_test':
                checked_process = process
                def stop_test():
                    if checked_process.poll() is None:
                        checked_process.send_signal(signal.SIGINT)
                timer = threading.Timer(120, stop_test)
                timer.daemon = True
                timer.start()
            state_file.write_text(json.dumps(dict(pid=process.pid, output=str(output))))
        elif action == 'stop':
            if is_running():
                os.kill(process.pid if process is not None else detached_pid, signal.SIGINT)
        else:
            raise ValueError('Unknown training action.')
    return status()

def stop_and_wait(timeout=30):
    command('stop')
    deadline = time.monotonic() + timeout
    while status()['running']:
        if time.monotonic() >= deadline:
            raise RuntimeError('学習の停止待ちがタイムアウトしました。UIは終了せず保持します。')
        time.sleep(.1)
