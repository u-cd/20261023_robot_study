"""Behavior-clone the existing CleanRL Actor from successful manual episodes."""
import argparse
import json
from pathlib import Path
from types import SimpleNamespace

import cv2
import gymnasium as gym
import numpy as np
import torch

from ppo_continuous_action import Agent
from resnet_encoder import ResNetObservation

FORMAT = 'cleanrl-bc-resnet18-v1'


def train(data, output, log_dir, epochs=50, batch_size=64, max_episodes=None):
    if epochs < 1 or batch_size < 1:
        raise ValueError('epochs and batch_size must be positive.')
    log_dir.mkdir(parents=True, exist_ok=True)
    episodes = []
    for path in sorted(data.glob('*/episode.json')):
        if json.loads(path.read_text()).get('status') == 'success':
            rows = [json.loads(line) for line in path.with_name('samples.jsonl').read_text().splitlines()]
            if rows:
                episodes.append((path.parent, rows))
    if max_episodes is not None:
        if max_episodes < 1:
            raise ValueError('max_episodes must be positive.')
        episodes = episodes[:max_episodes]
    if not episodes:
        raise ValueError('成功した実演をUIから保存してください。')
    # Hold out whole demonstrations when several are available.
    val_count = max(1, len(episodes)//5) if len(episodes) > 1 else 0
    train_count = len(episodes)-val_count
    (log_dir/'dataset.json').write_text(json.dumps([
        dict(folder=str(folder.resolve()), samples=len(rows), split='train' if i < train_count else 'validation')
        for i, (folder, rows) in enumerate(episodes)], indent=2))
    print(f'BC episodes={len(episodes)} train={train_count} validation={val_count}; extracting ResNet features', flush=True)
    extractor = ResNetObservation(gym.Env())
    image_size = json.loads((episodes[0][0]/'episode.json').read_text())['config']['image_size']
    datasets = [[], []]
    actions = [[], []]
    for index, (folder, rows) in enumerate(episodes):
        metadata = json.loads((folder/'episode.json').read_text())
        if metadata['config']['image_size'] != image_size:
            raise ValueError('実演間で画像サイズが異なります。')
        group = 0 if index < train_count else 1
        for row in rows:
            frame = cv2.imread(str(folder/row['image']))
            if frame is None:
                raise ValueError(f'Missing image: {folder/row["image"]}')
            rgb = cv2.cvtColor(cv2.resize(frame, (image_size, image_size)), cv2.COLOR_BGR2RGB)
            observation = dict(image=rgb.transpose(2, 0, 1),
                               angles=np.asarray(row['angles'], np.float32)/180)
            action = np.asarray(row['action'], np.float32)
            if action.shape != (4,) or not np.isfinite(action).all() or (abs(action)>1).any():
                raise ValueError('Invalid demonstration action.')
            datasets[group].append(extractor.observation(observation))
            actions[group].append(action)
    features = np.asarray(datasets[0], np.float32)
    labels = torch.tensor(np.asarray(actions[0], np.float32))
    mean = features.mean(axis=0, dtype=np.float64)
    variance = features.var(axis=0, dtype=np.float64)
    def normalize(features):
        return torch.tensor(np.clip((features-mean)/np.sqrt(variance+1e-8), -10, 10), dtype=torch.float32)
    observations = normalize(features)
    validation = normalize(np.asarray(datasets[1], np.float32)) if datasets[1] else None
    validation_labels = torch.tensor(np.asarray(actions[1], np.float32)) if actions[1] else None
    spaces = SimpleNamespace(single_observation_space=gym.spaces.Box(-np.inf, np.inf, (517,), dtype=np.float32),
                             single_action_space=gym.spaces.Box(-1, 1, (4,), dtype=np.float32))
    agent = Agent(spaces)
    # Train the same Actor mean network that PPO will use. ResNet stays frozen.
    optimizer = torch.optim.Adam(agent.actor_mean.parameters(), lr=3e-4)
    best_score = float('inf')
    history = []
    checkpoint_path = log_dir / 'actor.pt'
    for epoch in range(1, epochs+1):
        indices = torch.randperm(len(observations))
        for start in range(0, len(indices), batch_size):
            batch = indices[start:start+batch_size]
            loss = (agent.actor_mean(observations[batch])-labels[batch]).square().mean()
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
        with torch.no_grad():
            train_loss = float((agent.actor_mean(observations)-labels).square().mean())
            val_loss = (float((agent.actor_mean(validation)-validation_labels).square().mean())
                        if validation is not None else None)
        score = val_loss if val_loss is not None else train_loss
        history.append(dict(epoch=epoch, train_mse=train_loss, validation_mse=val_loss))
        # 最良モデルと最新モデルを別々に保存する。最新には再開用の状態も含める。
        checkpoint = dict(format=FORMAT, agent=agent.state_dict(),
                          optimizer=optimizer.state_dict(), rng_state=torch.get_rng_state(),
                          obs_mean=mean, obs_var=variance, obs_count=len(features),
                          image_size=image_size, epoch=epoch, train_samples=len(features),
                          validation_samples=len(datasets[1]), initial_action_std=1.0)
        torch.save(checkpoint, log_dir/'actor_last.pt')
        if score < best_score:
            best_score = score
            torch.save(checkpoint, checkpoint_path)
        (log_dir/'metrics.json').write_text(json.dumps(history, indent=2))
        progress = dict(steps=epoch, total=epochs, episodes=len(episodes), successes=0, phase='behavior_cloning')
        temporary = log_dir / 'progress.tmp'
        temporary.write_text(json.dumps(progress))
        temporary.replace(log_dir/'progress.json')
        print(f'BC epoch={epoch}/{epochs} train_mse={train_loss:.5f} validation_mse={val_loss}', flush=True)
    # Publish only a completed run. A failed/interrupted training keeps the prior model.
    output.parent.mkdir(parents=True, exist_ok=True)
    for source, destination in (
            (checkpoint_path, output),
            (log_dir/'actor_last.pt', output.with_name(output.stem+'_last'+output.suffix))):
        temporary = destination.with_suffix('.tmp')
        temporary.write_bytes(source.read_bytes())
        temporary.replace(destination)
    (log_dir/'metrics.json').write_text(json.dumps(history, indent=2))
    progress['phase'] = 'completed'
    (log_dir/'progress.json').write_text(json.dumps(progress))
    return checkpoint_path


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--log-dir', type=Path, required=True)
    parser.add_argument('--epochs', type=int, default=50)
    parser.add_argument('--batch-size', type=int, default=64)
    parser.add_argument('--max-episodes', type=int, default=None)
    args = parser.parse_args()
    torch.set_num_threads(2)
    train(args.data, args.output, args.log_dir, args.epochs, args.batch_size, args.max_episodes)
