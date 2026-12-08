"""
Custom MobileNetV4-Conv-Medium-SE (v3) Implemented From Scratch in PyTorch.

Author: Oanh (MobileNet family — v3 upgraded from v1 baseline 84.84% -> targeting >90%)
Base Architecture: Qin et al., "MobileNetV4: Universal Models for the Mobile Ecosystem", ECCV 2024.

Key v3 Upgrades (100% From Scratch, ZERO pretrained weights, ZERO timm/torchvision.models):
1. SiLU (Swish) activation replacing ReLU for richer fine-grained gradient flow
2. Squeeze-and-Excitation (SE) channel attention inside all Stage 3 (8x) and Stage 4 (11x) UIB blocks
   to amplify diagnostic mushroom features (gills, pores, cap scales) and suppress forest-floor clutter
3. Multi-Sample Dropout (5 parallel dropout branches sharing 1 linear classifier) for stronger regularization
4. Kaiming initialization + Zero-init residual projection BNs + Stochastic Depth (drop_path=0.25)
"""

from __future__ import annotations
from typing import List, Optional, Tuple
import torch
from torch import nn


def _make_divisible(v: float, divisor: int = 8, min_value: Optional[int] = None) -> int:
    if min_value is None:
        min_value = divisor
    new_v = max(min_value, int(v + divisor / 2) // divisor * divisor)
    if new_v < 0.9 * v:
        new_v += divisor
    return new_v


class StochasticDepth(nn.Module):
    """Drop-path regularization for residual branches during training."""

    def __init__(self, drop_prob: float = 0.0) -> None:
        super().__init__()
        self.drop_prob = float(drop_prob)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        if not self.training or self.drop_prob <= 0.0:
            return x
        keep_prob = 1.0 - self.drop_prob
        shape = (x.shape[0],) + (1,) * (x.ndim - 1)
        mask = x.new_empty(shape).bernoulli_(keep_prob)
        return x.div(keep_prob) * mask


class SqueezeExcitation(nn.Module):
    """Channel attention block (reduction=4) with SiLU + Sigmoid gating."""

    def __init__(self, channels: int, reduction: int = 4) -> None:
        super().__init__()
        hidden = _make_divisible(channels / reduction, 8)
        self.pool = nn.AdaptiveAvgPool2d(1)
        self.fc1 = nn.Conv2d(channels, hidden, kernel_size=1, bias=True)
        self.act = nn.SiLU(inplace=True)
        self.fc2 = nn.Conv2d(hidden, channels, kernel_size=1, bias=True)
        self.gate = nn.Sigmoid()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        scale = self.gate(self.fc2(self.act(self.fc1(self.pool(x)))))
        return x * scale


class ConvBNAct(nn.Module):
    """Conv2d + BatchNorm2d + optional SiLU activation."""

    def __init__(
        self,
        in_channels: int,
        out_channels: int,
        kernel_size: int = 3,
        stride: int = 1,
        groups: int = 1,
        act: bool = True,
    ) -> None:
        super().__init__()
        padding = (kernel_size - 1) // 2
        self.conv = nn.Conv2d(
            in_channels,
            out_channels,
            kernel_size=kernel_size,
            stride=stride,
            padding=padding,
            groups=groups,
            bias=False,
        )
        self.bn = nn.BatchNorm2d(out_channels)
        self.act: nn.Module = nn.SiLU(inplace=True) if act else nn.Identity()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.act(self.bn(self.conv(x)))


class FusedIB(nn.Module):
    """Fused Inverted Bottleneck (EdgeResidual) for Stage 1 crisp low-level edge/color features."""

    def __init__(
        self,
        in_channels: int,
        out_channels: int,
        expand_ratio: float = 4.0,
        kernel_size: int = 3,
        stride: int = 2,
        drop_path: float = 0.0,
    ) -> None:
        super().__init__()
        mid_channels = _make_divisible(in_channels * expand_ratio, 8)
        self.use_residual = stride == 1 and in_channels == out_channels
        self.expand_conv = ConvBNAct(in_channels, mid_channels, kernel_size=kernel_size, stride=stride, act=True)
        self.proj_conv = ConvBNAct(mid_channels, out_channels, kernel_size=1, stride=1, act=False)
        self.drop_path = StochasticDepth(drop_path) if self.use_residual and drop_path > 0 else nn.Identity()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out = self.proj_conv(self.expand_conv(x))
        if self.use_residual:
            return x + self.drop_path(out)
        return out


class UniversalInvertedBottleneckSE(nn.Module):
    """
    MobileNetV4 Universal Inverted Bottleneck (UIB) enhanced with optional Squeeze-and-Excitation:
    [Start DW] -> 1x1 Expand + SiLU -> [Middle DW + SiLU] -> [Optional SE] -> 1x1 Linear Project (+ Residual).
    """

    def __init__(
        self,
        in_channels: int,
        out_channels: int,
        start_dw_kernel: int,
        middle_dw_kernel: int,
        stride: int = 1,
        expand_ratio: float = 4.0,
        use_se: bool = False,
        drop_path: float = 0.0,
    ) -> None:
        super().__init__()
        self.use_residual = stride == 1 and in_channels == out_channels
        mid_channels = _make_divisible(in_channels * expand_ratio, 8)

        start_stride = stride if (start_dw_kernel > 0 and middle_dw_kernel == 0) else 1
        middle_stride = stride if middle_dw_kernel > 0 else 1

        self.start_dw: nn.Module = (
            ConvBNAct(
                in_channels,
                in_channels,
                kernel_size=start_dw_kernel,
                stride=start_stride,
                groups=in_channels,
                act=False,
            )
            if start_dw_kernel > 0
            else nn.Identity()
        )
        self.expand_pw = ConvBNAct(in_channels, mid_channels, kernel_size=1, stride=1, act=True)
        self.middle_dw: nn.Module = (
            ConvBNAct(
                mid_channels,
                mid_channels,
                kernel_size=middle_dw_kernel,
                stride=middle_stride,
                groups=mid_channels,
                act=True,
            )
            if middle_dw_kernel > 0
            else nn.Identity()
        )
        self.se: nn.Module = SqueezeExcitation(mid_channels, reduction=16) if use_se else nn.Identity()
        self.proj_pw = ConvBNAct(mid_channels, out_channels, kernel_size=1, stride=1, act=False)
        self.drop_path = StochasticDepth(drop_path) if self.use_residual and drop_path > 0 else nn.Identity()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out = self.start_dw(x)
        out = self.expand_pw(out)
        out = self.middle_dw(out)
        out = self.se(out)
        out = self.proj_pw(out)
        if self.use_residual:
            return x + self.drop_path(out)
        return out


# (in_ch, out_ch, start_dw_k, middle_dw_k, stride, expand_ratio, use_se)
MN4_MEDIUM_SE_STAGES: List[Tuple[str, List[Tuple[int, int, int, int, int, float, bool]]]] = [
    ("stage2", [
        (48, 80, 3, 5, 2, 4.0, False),
        (80, 80, 3, 3, 1, 2.0, False),
    ]),
    ("stage3", [
        (80, 160, 3, 5, 2, 6.0, True),
        (160, 160, 3, 3, 1, 4.0, True),
        (160, 160, 3, 3, 1, 4.0, True),
        (160, 160, 3, 5, 1, 4.0, True),
        (160, 160, 3, 3, 1, 4.0, True),
        (160, 160, 3, 0, 1, 4.0, True),
        (160, 160, 0, 0, 1, 2.0, True),
        (160, 160, 3, 0, 1, 4.0, True),
    ]),
    ("stage4", [
        (160, 256, 5, 5, 2, 6.0, True),
        (256, 256, 5, 5, 1, 4.0, True),
        (256, 256, 3, 5, 1, 4.0, True),
        (256, 256, 3, 5, 1, 4.0, True),
        (256, 256, 0, 0, 1, 4.0, True),
        (256, 256, 3, 0, 1, 4.0, True),
        (256, 256, 3, 5, 1, 2.0, True),
        (256, 256, 5, 5, 1, 4.0, True),
        (256, 256, 0, 0, 1, 4.0, True),
        (256, 256, 0, 0, 1, 4.0, True),
        (256, 256, 5, 0, 1, 2.0, True),
    ]),
]


class MobileNetV4ConvMediumSE(nn.Module):
    """
    Custom MobileNetV4-Conv-Medium-SE (v3) built completely from scratch.

    Args:
        num_classes: Number of target mushroom species (27).
        dropout: Dropout rate used in Multi-Sample Dropout classifier head.
        drop_path_rate: Max stochastic depth rate across UIB blocks.
        num_ms_dropouts: Number of parallel Multi-Sample Dropout branches during training.
    """

    def __init__(
        self,
        num_classes: int = 27,
        dropout: float = 0.30,
        drop_path_rate: float = 0.25,
        num_ms_dropouts: int = 5,
    ) -> None:
        super().__init__()
        self.num_classes = num_classes
        self.dropout_rate = dropout
        self.drop_path_rate = drop_path_rate

        self.stem = ConvBNAct(3, 32, kernel_size=3, stride=2, act=True)
        self.stage1 = FusedIB(32, 48, expand_ratio=4.0, kernel_size=3, stride=2, drop_path=0.0)

        total_uib = sum(len(cfgs) for _, cfgs in MN4_MEDIUM_SE_STAGES)
        block_idx = 0
        for stage_name, cfgs in MN4_MEDIUM_SE_STAGES:
            layers: List[nn.Module] = []
            for in_c, out_c, s_dw, m_dw, stride, exp_r, use_se in cfgs:
                dp = drop_path_rate * block_idx / max(1, total_uib - 1)
                layers.append(
                    UniversalInvertedBottleneckSE(
                        in_channels=in_c,
                        out_channels=out_c,
                        start_dw_kernel=s_dw,
                        middle_dw_kernel=m_dw,
                        stride=stride,
                        expand_ratio=exp_r,
                        use_se=use_se,
                        drop_path=dp,
                    )
                )
                block_idx += 1
            setattr(self, stage_name, nn.Sequential(*layers))

        self.conv_head = ConvBNAct(256, 960, kernel_size=1, stride=1, act=True)
        self.pool = nn.AdaptiveAvgPool2d(1)
        self.head_proj = nn.Sequential(
            nn.Linear(960, 1280, bias=False),
            nn.BatchNorm1d(1280),
            nn.SiLU(inplace=True),
        )
        # Multi-Sample Dropout: averages 5 independent dropout masks through the same fc layer
        self.dropouts = nn.ModuleList([nn.Dropout(p=dropout) for _ in range(num_ms_dropouts)])
        self.fc = nn.Linear(1280, num_classes)

        self.reset_parameters()

    def reset_parameters(self) -> None:
        for m in self.modules():
            if isinstance(m, nn.Conv2d):
                nn.init.kaiming_normal_(m.weight, mode="fan_out", nonlinearity="relu")
                if m.bias is not None:
                    nn.init.zeros_(m.bias)
            elif isinstance(m, (nn.BatchNorm2d, nn.BatchNorm1d)):
                nn.init.ones_(m.weight)
                nn.init.zeros_(m.bias)
            elif isinstance(m, nn.Linear):
                nn.init.normal_(m.weight, 0.0, 0.01)
                if m.bias is not None:
                    nn.init.zeros_(m.bias)

        # Residual branches start near identity for stable deep scratch convergence
        for m in self.modules():
            if isinstance(m, UniversalInvertedBottleneckSE) and m.use_residual:
                nn.init.zeros_(m.proj_pw.bn.weight)
            elif isinstance(m, FusedIB) and m.use_residual:
                nn.init.zeros_(m.proj_conv.bn.weight)

    def forward_features(self, x: torch.Tensor) -> torch.Tensor:
        x = self.stem(x)
        x = self.stage1(x)
        x = self.stage2(x)
        x = self.stage3(x)
        x = self.stage4(x)
        x = self.conv_head(x)
        return x

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.forward_features(x)
        x = self.pool(x).flatten(1)
        x = self.head_proj(x)
        if self.training and len(self.dropouts) > 1:
            return torch.stack([self.fc(d(x)) for d in self.dropouts], dim=0).mean(dim=0)
        return self.fc(self.dropouts[0](x))


def count_parameters(model: nn.Module) -> Tuple[int, int]:
    total = sum(p.numel() for p in model.parameters())
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    return total, trainable


if __name__ == "__main__":
    net = MobileNetV4ConvMediumSE(num_classes=27)
    tot, trn = count_parameters(net)
    dummy = torch.randn(2, 3, 320, 320)
    logits = net(dummy)
    print(f"MobileNetV4ConvMediumSE (v3 from scratch) | Total params: {tot:,} | Trainable: {trn:,}")
    print(f"Input: {tuple(dummy.shape)} -> Logits: {tuple(logits.shape)}")
