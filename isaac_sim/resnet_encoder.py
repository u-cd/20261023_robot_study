"""RGBからPPO用特徴を抽出する固定ResNet18。実機でも同じ前処理を使う。"""
import torch
from torch import nn
from torch.nn import functional as F
from torchvision.models import ResNet18_Weights, resnet18


class ResNetEncoder(nn.Module):
    output_size = 512

    def __init__(self):
        super().__init__()
        network = resnet18(weights=ResNet18_Weights.DEFAULT)
        self.network = nn.Sequential(*list(network.children())[:-1])
        self.network.requires_grad_(False)
        self.register_buffer('mean', torch.tensor([.485, .456, .406]).view(1, 3, 1, 1))
        self.register_buffer('std', torch.tensor([.229, .224, .225]).view(1, 3, 1, 1))
        self.eval()

    def train(self, mode=True):
        # BatchNormを含め、PPO学習中も事前学習時の統計を維持する。
        return super().train(False)

    @torch.no_grad()
    def forward(self, rgb):
        """uint8 NHWC RGB → float32 N×512。4:3画像を歪めず余白付き224角へ。"""
        if rgb.ndim != 4 or rgb.shape[-1] != 3 or rgb.dtype != torch.uint8:
            raise ValueError('RGB must be uint8 with shape (N, H, W, 3)')
        pixels = rgb.permute(0, 3, 1, 2).float() / 255
        height, width = pixels.shape[-2:]
        ratio = 224 / max(height, width)
        size = (max(1, round(height * ratio)), max(1, round(width * ratio)))
        pixels = F.interpolate(pixels, size=size, mode='bilinear', align_corners=False,
                               antialias=True)
        # 正規化後の0はImageNet平均色。背景の余白もこの色にする。
        pixels = (pixels - self.mean) / self.std
        dh, dw = 224 - size[0], 224 - size[1]
        pixels = F.pad(pixels, (dw // 2, dw - dw // 2, dh // 2, dh - dh // 2))
        return self.network(pixels).flatten(1)
