"""Model definitions: one honest baseline, one transfer-learning model.

Both are small enough to train on CPU in minutes, because that is the hardware this
project actually has. Anything heavier would be a claim we cannot execute.
"""
from __future__ import annotations

import torch
import torch.nn as nn


class SmallCNN(nn.Module):
    """A plain 3-block CNN. The baseline a reviewer can read in one sitting.

    Its job is to answer "how much of the score comes from the fancy model?" If
    transfer learning cannot beat this, the transfer learning is not earning its place.
    """

    def __init__(self, num_classes: int, in_channels: int = 3) -> None:
        super().__init__()
        self.features = nn.Sequential(
            nn.Conv2d(in_channels, 32, 3, padding=1), nn.BatchNorm2d(32), nn.ReLU(),
            nn.Conv2d(32, 32, 3, padding=1), nn.BatchNorm2d(32), nn.ReLU(),
            nn.MaxPool2d(2),
            nn.Conv2d(32, 64, 3, padding=1), nn.BatchNorm2d(64), nn.ReLU(),
            nn.Conv2d(64, 64, 3, padding=1), nn.BatchNorm2d(64), nn.ReLU(),
            nn.MaxPool2d(2),
            nn.Conv2d(64, 128, 3, padding=1), nn.BatchNorm2d(128), nn.ReLU(),
        )
        self.head = nn.Sequential(
            nn.AdaptiveAvgPool2d(1), nn.Flatten(),
            nn.Dropout(0.3), nn.Linear(128, num_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.head(self.features(x))

    @property
    def cam_target_layer(self) -> nn.Module:
        return self.features[-1]


class TransferResNet18(nn.Module):
    """ResNet18 with ImageNet weights, final layer resized to the task.

    The pretrained weights are a documented input, not a result. They were trained on
    natural images, not medical ones, and that is recorded in the run metadata so
    nobody mistakes "pretrained" for "trained on cancer data".
    """

    WEIGHTS = "ResNet18_Weights.IMAGENET1K_V1"

    def __init__(self, num_classes: int, pretrained: bool = True,
                 freeze_backbone: bool = False) -> None:
        super().__init__()
        from torchvision.models import ResNet18_Weights, resnet18

        weights = ResNet18_Weights.IMAGENET1K_V1 if pretrained else None
        self.net = resnet18(weights=weights)
        self.pretrained = pretrained
        if freeze_backbone:
            for name, p in self.net.named_parameters():
                if not name.startswith("fc."):
                    p.requires_grad = False
        self.net.fc = nn.Linear(self.net.fc.in_features, num_classes)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)

    @property
    def cam_target_layer(self) -> nn.Module:
        return self.net.layer4[-1]


def build_model(arch: str, num_classes: int, in_channels: int = 3) -> nn.Module:
    if arch == "small_cnn":
        return SmallCNN(num_classes, in_channels)
    if arch == "resnet18":
        return TransferResNet18(num_classes)
    raise ValueError(f"unknown architecture {arch!r}; use small_cnn or resnet18")


def count_parameters(model: nn.Module) -> int:
    return sum(p.numel() for p in model.parameters() if p.requires_grad)
