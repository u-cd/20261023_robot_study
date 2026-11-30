"""Evaluate the behavior-cloned Actor mean on the real arm without PPO updates."""
import argparse
import json
from pathlib import Path
from types import SimpleNamespace

import torch
import numpy as np

from ppo_continuous_action import Agent, make_env


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--checkpoint', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--steps', type=int, default=400)
    args = parser.parse_args()
    if args.steps is not None and args.steps < 1:
        parser.error('steps must be positive')
    torch.set_num_threads(2)
    checkpoint = torch.load(args.checkpoint, map_location='cpu', weights_only=False)
    if checkpoint.get('format') != 'cleanrl-bc-resnet18-v1':
        raise ValueError('Unsupported BC checkpoint.')
    args.output.mkdir(parents=True, exist_ok=False)
    env = make_env('RealRobot-SpongeLift-v0', 0, False, 'bc-evaluation', .99, checkpoint)()
    # 実機テストの上限は--steps（既定400）。PPO学習用の100ステップ上限は適用しない。
    env.unwrapped.config['episode_steps'] = float('inf')
    try:
        spaces = SimpleNamespace(single_observation_space=env.observation_space,
                                 single_action_space=env.action_space)
        agent = Agent(spaces)
        agent.load_state_dict(checkpoint['agent'])
        observation, _ = env.reset()
        step = 0
        while args.steps is None or step < args.steps:
            step += 1
            with torch.no_grad():
                action = agent.actor_mean(torch.as_tensor(observation).unsqueeze(0))[0].numpy()
            observation, reward, terminated, truncated, info = env.step(action)
            progress = dict(steps=step, total=args.steps, episodes=int(terminated or truncated),
                            successes=int(info.get('is_success', False)), phase='evaluating_bc')
            temporary = args.output/'progress.tmp'
            temporary.write_text(json.dumps(progress))
            temporary.replace(args.output/'progress.json')
            print(f'BC evaluation step={step} action={action.tolist()} success={info.get("is_success")}', flush=True)
            if terminated or truncated:
                break
        progress['phase'] = 'completed'
        (args.output/'progress.json').write_text(json.dumps(progress))
    finally:
        env.close()
