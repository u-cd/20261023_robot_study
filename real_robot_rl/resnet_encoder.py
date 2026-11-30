"""Frozen torchvision ResNet18 observations for the CleanRL PPO policy."""
import gymnasium as gym
import numpy as np
import torch
from torch import nn
from torchvision.models import ResNet18_Weights, resnet18


class ResNetObservation(gym.ObservationWrapper):
    def __init__(self, env):
        super().__init__(env)
        weights = ResNet18_Weights.DEFAULT
        network = resnet18(weights=weights)
        self.encoder = nn.Sequential(*list(network.children())[:-1])
        self.encoder.requires_grad_(False)
        self.encoder.eval()
        # 注意：事前学習済み重みの標準前処理はリサイズ後に中央224×224を切り抜く。
        # 256×256の場合は上下左右各16pxが失われるため、画面端の対象が欠けることがある。
        self.preprocess = weights.transforms()
        self.observation_space = gym.spaces.Box(-np.inf, np.inf, (517,), dtype=np.float32)

    @torch.inference_mode()
    def observation(self, observation):
        image = torch.from_numpy(np.ascontiguousarray(observation['image']))
        pixels = self.preprocess(image).unsqueeze(0)
        features = self.encoder(pixels).flatten().numpy()
        return np.concatenate((features, observation['angles'])).astype(np.float32)
