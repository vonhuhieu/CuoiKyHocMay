"""
models/densenet.py - HỌ MÔ HÌNH DENSENET, TỰ XÂY DỰNG TỪ ĐẦU BẰNG PYTORCH
=========================================================================
Không dùng torchvision.models, không tải trọng số pretrained: mọi lớp được
khai báo thủ công từ nn.Conv2d / nn.BatchNorm2d / nn.Linear và khởi tạo ngẫu nhiên.

Tham khảo: G. Huang, Z. Liu, L. van der Maaten, K. Q. Weinberger,
"Densely Connected Convolutional Networks", CVPR 2017 (DenseNet-BC).

Đặc điểm cốt lõi của DenseNet-BC:
  1. Kết nối dày đặc (Dense Connectivity): mỗi lớp nhận toàn bộ feature maps của
     các lớp trước đó trong cùng DenseBlock qua phép ghép kênh torch.cat(..., dim=1),
     giúp tái sử dụng đặc trưng và truyền gradient trực tiếp hơn.
  2. Bottleneck (B): mỗi DenseLayer dùng BN-ReLU-Conv(1x1) giảm số kênh xuống 4*k
     trước khi qua BN-ReLU-Conv(3x3) sinh k feature maps mới (growth_rate = k).
  3. Compression (C): Transition Layer giữa các DenseBlock nén số kênh theo hệ số
     theta = 0.5 bằng Conv(1x1) + AvgPool(2x2) giúp mô hình gọn và chống overfit.

Các biến thể hỗ trợ:
  - densenet121 : block (6, 12, 24, 16), k=32, init=64  -> 121 lớp trọng số
  - densenet169 : block (6, 12, 32, 32), k=32, init=64  -> 169 lớp trọng số
  - densenet201 : block (6, 12, 48, 32), k=32, init=64  -> 201 lớp trọng số (mặc định)
  - densenet161 : block (6, 12, 36, 24), k=48, init=96  -> 161 lớp trọng số

Đầu ra: forward() trả về logits (B, num_classes). predict_proba() áp dụng Softmax
để thu được vector xác suất có tổng bằng 1.
"""
from collections import OrderedDict

import torch
import torch.nn as nn
import torch.nn.functional as F
import torch.utils.checkpoint as cp


class DenseLayer(nn.Module):
    """Một đơn vị Bottleneck Pre-activation: BN-ReLU-Conv1x1 -> BN-ReLU-Conv3x3."""

    def __init__(self, num_input_features, growth_rate, bn_size=4, drop_rate=0.0,
                 memory_efficient=False):
        super().__init__()
        inter_channels = bn_size * growth_rate
        self.norm1 = nn.BatchNorm2d(num_input_features)
        self.relu1 = nn.ReLU(inplace=True)
        self.conv1 = nn.Conv2d(num_input_features, inter_channels, kernel_size=1, stride=1, bias=False)

        self.norm2 = nn.BatchNorm2d(inter_channels)
        self.relu2 = nn.ReLU(inplace=True)
        self.conv2 = nn.Conv2d(inter_channels, growth_rate, kernel_size=3, stride=1, padding=1, bias=False)

        self.drop_rate = float(drop_rate)
        self.memory_efficient = bool(memory_efficient)

    def bn_function(self, inputs):
        concated = torch.cat(inputs, dim=1)
        return self.conv1(self.relu1(self.norm1(concated)))

    def forward(self, inputs):
        prev_features = [inputs] if isinstance(inputs, torch.Tensor) else inputs
        if self.memory_efficient and any(t.requires_grad for t in prev_features):
            bottleneck_out = cp.checkpoint(self.bn_function, prev_features, use_reentrant=False)
        else:
            bottleneck_out = self.bn_function(prev_features)

        new_features = self.conv2(self.relu2(self.norm2(bottleneck_out)))
        if self.drop_rate > 0:
            new_features = F.dropout(new_features, p=self.drop_rate, training=self.training)
        return new_features


class DenseBlock(nn.ModuleDict):
    """Một khối Dense gồm num_layers lớp DenseLayer nối tiếp theo cơ chế ghép kênh."""

    def __init__(self, num_layers, num_input_features, bn_size, growth_rate,
                 drop_rate=0.0, memory_efficient=False):
        super().__init__()
        for i in range(num_layers):
            layer = DenseLayer(
                num_input_features=num_input_features + i * growth_rate,
                growth_rate=growth_rate,
                bn_size=bn_size,
                drop_rate=drop_rate,
                memory_efficient=memory_efficient,
            )
            self.add_module(f"denselayer{i + 1}", layer)

    def forward(self, init_features):
        features = [init_features]
        for layer in self.values():
            features.append(layer(features))
        return torch.cat(features, dim=1)


class Transition(nn.Sequential):
    """Lớp chuyển tiếp giữa hai DenseBlock: BN -> ReLU -> Conv1x1 (nén kênh) -> AvgPool2x2."""

    def __init__(self, num_input_features, num_output_features):
        super().__init__()
        self.norm = nn.BatchNorm2d(num_input_features)
        self.relu = nn.ReLU(inplace=True)
        self.conv = nn.Conv2d(num_input_features, num_output_features, kernel_size=1, stride=1, bias=False)
        self.pool = nn.AvgPool2d(kernel_size=2, stride=2)


class DenseNet(nn.Module):
    """Kiến trúc DenseNet-BC hoàn chỉnh tự cài đặt từ đầu."""

    def __init__(self, growth_rate=32, block_config=(6, 12, 48, 32), num_init_features=64,
                 bn_size=4, compression=0.5, drop_rate=0.0, head_dropout=0.2,
                 num_classes=27, in_channels=3, stem_type="imagenet", memory_efficient=False):
        super().__init__()
        self.growth_rate = growth_rate
        self.block_config = tuple(block_config)
        self.num_classes = num_classes
        self.stem_type = stem_type

        # ----- 1. Stem đầu vào -----
        if stem_type == "imagenet":
            stem_layers = OrderedDict([
                ("conv0", nn.Conv2d(in_channels, num_init_features, kernel_size=7, stride=2, padding=3, bias=False)),
                ("norm0", nn.BatchNorm2d(num_init_features)),
                ("relu0", nn.ReLU(inplace=True)),
                ("pool0", nn.MaxPool2d(kernel_size=3, stride=2, padding=1)),
            ])
        elif stem_type == "cifar":
            stem_layers = OrderedDict([
                ("conv0", nn.Conv2d(in_channels, num_init_features, kernel_size=3, stride=1, padding=1, bias=False)),
                ("norm0", nn.BatchNorm2d(num_init_features)),
                ("relu0", nn.ReLU(inplace=True)),
            ])
        else:
            raise ValueError(f"stem_type không hợp lệ: {stem_type}")

        self.features = nn.Sequential(stem_layers)

        # ----- 2. Các DenseBlock và Transition Layer -----
        num_features = num_init_features
        for i, num_layers in enumerate(self.block_config):
            block = DenseBlock(
                num_layers=num_layers,
                num_input_features=num_features,
                bn_size=bn_size,
                growth_rate=growth_rate,
                drop_rate=drop_rate,
                memory_efficient=memory_efficient,
            )
            self.features.add_module(f"denseblock{i + 1}", block)
            num_features = num_features + num_layers * growth_rate

            if i != len(self.block_config) - 1:
                out_features = int(num_features * compression)
                trans = Transition(num_input_features=num_features, num_output_features=out_features)
                self.features.add_module(f"transition{i + 1}", trans)
                num_features = out_features

        # Chuẩn hóa cuối cùng trước Global Average Pooling
        self.features.add_module("norm5", nn.BatchNorm2d(num_features))
        self.features.add_module("relu5", nn.ReLU(inplace=True))

        # ----- 3. Global Average Pooling & Classifier Head -----
        self.pool = nn.AdaptiveAvgPool2d((1, 1))
        self.dropout = nn.Dropout(head_dropout) if head_dropout > 0 else nn.Identity()
        self.classifier = nn.Linear(num_features, num_classes)
        self.num_features = num_features

        self._init_weights()

    def _init_weights(self):
        """Khởi tạo ngẫu nhiên hoàn toàn (KHÔNG pretrained)."""
        for m in self.modules():
            if isinstance(m, nn.Conv2d):
                nn.init.kaiming_normal_(m.weight, mode="fan_out", nonlinearity="relu")
            elif isinstance(m, nn.BatchNorm2d):
                nn.init.ones_(m.weight)
                nn.init.zeros_(m.bias)
            elif isinstance(m, nn.Linear):
                nn.init.normal_(m.weight, 0, 0.01)
                nn.init.zeros_(m.bias)

    def forward(self, x):
        """x: (B, 3, H, W) -> logits (B, num_classes)."""
        feat = self.features(x)
        pooled = self.pool(feat).flatten(1)
        return self.classifier(self.dropout(pooled))

    @torch.no_grad()
    def predict_proba(self, x):
        """Đầu ra xác suất Softmax(logits), mỗi hàng có tổng = 1."""
        return F.softmax(self.forward(x), dim=1)


# ---------------------------------------------------------------------------
# Các hàm tạo biến thể trong họ DenseNet
# ---------------------------------------------------------------------------
def densenet121(**kwargs):
    kwargs.setdefault("growth_rate", 32)
    kwargs.setdefault("num_init_features", 64)
    return DenseNet(block_config=(6, 12, 24, 16), **kwargs)


def densenet169(**kwargs):
    kwargs.setdefault("growth_rate", 32)
    kwargs.setdefault("num_init_features", 64)
    return DenseNet(block_config=(6, 12, 32, 32), **kwargs)


def densenet201(**kwargs):
    """Phiên bản mặc định theo bảng phân công: 201 lớp có trọng số."""
    kwargs.setdefault("growth_rate", 32)
    kwargs.setdefault("num_init_features", 64)
    return DenseNet(block_config=(6, 12, 48, 32), **kwargs)


def densenet161(**kwargs):
    """Phiên bản độ chính xác ImageNet cao nhất họ DenseNet (growth_rate=48)."""
    kwargs.setdefault("growth_rate", 48)
    kwargs.setdefault("num_init_features", 96)
    return DenseNet(block_config=(6, 12, 36, 24), **kwargs)


if __name__ == "__main__":
    m = densenet201(num_classes=27)
    x = torch.randn(2, 3, 224, 224)
    p = m.predict_proba(x)
    n_conv = sum(1 for mod in m.modules() if isinstance(mod, nn.Conv2d))
    n_fc = sum(1 for mod in m.modules() if isinstance(mod, nn.Linear))
    print(f"DenseNet-201 | Conv={n_conv}, FC={n_fc}, Total weighted layers={n_conv + n_fc}")
    print("Output:", p.shape, "| tổng xác suất mỗi ảnh:", p.sum(1).tolist())
    print("Tổng tham số:", f"{sum(t.numel() for t in m.parameters()):,}")
