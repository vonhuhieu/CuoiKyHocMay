"""
models/vgg.py - HỌ MÔ HÌNH VGG, TỰ XÂY DỰNG TỪ ĐẦU BẰNG PYTORCH
================================================================
Không dùng torchvision.models, không tải trọng số pretrained: mọi lớp được
khai báo thủ công từ nn.Conv2d / nn.BatchNorm2d / nn.Linear và khởi tạo ngẫu nhiên.

Tham khảo: K. Simonyan, A. Zisserman, "Very Deep Convolutional Networks for
Large-Scale Image Recognition", ICLR 2015 (VGG) + S. Ioffe, C. Szegedy,
"Batch Normalization", ICML 2015.

Vì sao chọn VGG19-BN?
  - VGG19 = 16 lớp Conv 3x3 + 3 lớp Fully-connected = 19 lớp có trọng số.
  - Thêm BatchNorm sau mỗi Conv giúp huấn luyện từ đầu ổn định, hội tụ nhanh
    và chính xác hơn: trên ImageNet VGG19-BN đạt top-1 74.2% so với 72.4% của
    VGG19 gốc -> đây là phiên bản VGG19 có độ chính xác cao nhất.

Phần đầu phân loại (head):
  - "classic": giống bài báo gốc  AdaptiveAvgPool(7x7) -> FC4096 -> FC4096 -> FC(n)
               (~140 triệu tham số, rất dễ overfit với ~6 nghìn ảnh)
  - "gap"    : GlobalAvgPool -> FC512 -> FC512 -> FC(n)   (mặc định, ~20 triệu tham số)
               vẫn giữ đúng 3 lớp FC (tổng 19 lớp trọng số) nhưng gọn hơn, hợp dữ liệu nhỏ,
               đây cũng là cách các bản VGG cho CIFAR thường dùng.

Đầu ra: forward() trả về logits (n lớp). predict_proba() áp dụng Softmax ->
vector xác suất n lớp, tổng bằng 1. Khi huấn luyện, Softmax được gộp vào
CrossEntropyLoss (log-softmax) để ổn định số học.
"""
import torch
import torch.nn as nn
import torch.nn.functional as F

# Số = số kênh của 1 lớp Conv 3x3 (stride 1, padding 1); "M" = MaxPool 2x2 (stride 2)
VGG_CFGS = {
    "vgg11": [64, "M", 128, "M", 256, 256, "M", 512, 512, "M", 512, 512, "M"],
    "vgg13": [64, 64, "M", 128, 128, "M", 256, 256, "M", 512, 512, "M", 512, 512, "M"],
    "vgg16": [64, 64, "M", 128, 128, "M", 256, 256, 256, "M", 512, 512, 512, "M", 512, 512, 512, "M"],
    "vgg19": [64, 64, "M", 128, 128, "M", 256, 256, 256, 256, "M",
              512, 512, 512, 512, "M", 512, 512, 512, 512, "M"],
}


class ConvBNReLU(nn.Sequential):
    """Conv 3x3 -> (BatchNorm) -> ReLU : đơn vị cơ bản của VGG."""

    def __init__(self, in_channels, out_channels, batch_norm=True):
        layers = [nn.Conv2d(in_channels, out_channels, kernel_size=3, stride=1, padding=1,
                            bias=not batch_norm)]  # có BN thì bias của Conv là thừa
        if batch_norm:
            layers.append(nn.BatchNorm2d(out_channels))
        layers.append(nn.ReLU(inplace=True))
        super().__init__(*layers)


class VGGBlock(nn.Sequential):
    """1 block của VGG: nhiều ConvBNReLU cùng số kênh + MaxPool 2x2 (giảm 1/2 kích thước)."""

    def __init__(self, in_channels, out_channels, num_convs, batch_norm=True):
        layers = []
        for i in range(num_convs):
            layers.append(ConvBNReLU(in_channels if i == 0 else out_channels, out_channels, batch_norm))
        layers.append(nn.MaxPool2d(kernel_size=2, stride=2))
        super().__init__(*layers)


class VGG(nn.Module):
    """Mạng VGG tổng quát, xây từ danh sách cấu hình (VGG_CFGS)."""

    def __init__(self, cfg, num_classes=27, in_channels=3, batch_norm=True,
                 head="gap", hidden_dim=512, dropout=0.5):
        super().__init__()
        self.num_classes = num_classes
        self.head_type = head

        # ----- Phần trích đặc trưng: 5 block Conv -----
        blocks, convs, c_in = [], [], in_channels
        for v in cfg:
            if v == "M":
                blocks.append(VGGBlock(c_in, convs[0], len(convs), batch_norm))
                c_in, convs = convs[0], []
            else:
                convs.append(v)
        self.features = nn.Sequential(*blocks)
        feat_ch = c_in  # 512

        # ----- Phần phân loại: 3 lớp Fully-connected -----
        if head == "classic":
            self.pool = nn.AdaptiveAvgPool2d((7, 7))
            in_fc, hidden_dim = feat_ch * 7 * 7, 4096
        elif head == "gap":
            self.pool = nn.AdaptiveAvgPool2d((1, 1))
            in_fc = feat_ch
        else:
            raise ValueError(f"head không hợp lệ: {head}")
        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Linear(in_fc, hidden_dim), nn.ReLU(inplace=True), nn.Dropout(dropout),
            nn.Linear(hidden_dim, hidden_dim), nn.ReLU(inplace=True), nn.Dropout(dropout),
            nn.Linear(hidden_dim, num_classes),
        )
        self._init_weights()

    def _init_weights(self):
        """Khởi tạo ngẫu nhiên - KHÔNG dùng trọng số pretrained.
        Conv & FC ẩn: He/Kaiming (giữ nguyên độ lớn tín hiệu qua ReLU);
        FC cuối: N(0, 0.01) để xác suất ban đầu gần đều (~1/số lớp)."""
        linears = [m for m in self.modules() if isinstance(m, nn.Linear)]
        for m in self.modules():
            if isinstance(m, nn.Conv2d):
                nn.init.kaiming_normal_(m.weight, mode="fan_out", nonlinearity="relu")
                if m.bias is not None:
                    nn.init.zeros_(m.bias)
            elif isinstance(m, (nn.BatchNorm2d, nn.BatchNorm1d)):
                nn.init.ones_(m.weight)
                nn.init.zeros_(m.bias)
            elif isinstance(m, nn.Linear):
                if m is linears[-1]:
                    nn.init.normal_(m.weight, 0, 0.01)
                else:
                    nn.init.kaiming_normal_(m.weight, mode="fan_in", nonlinearity="relu")
                nn.init.zeros_(m.bias)

    def forward(self, x):
        """x: (B, 3, H, W) -> logits (B, num_classes)."""
        x = self.features(x)
        x = self.pool(x)
        return self.classifier(x)

    @torch.no_grad()
    def predict_proba(self, x):
        """Đầu ra xác suất: Softmax(logits), mỗi hàng có tổng = 1."""
        return F.softmax(self.forward(x), dim=1)


# ---------------------------------------------------------------------------
# Các hàm tạo mô hình (factory)
# ---------------------------------------------------------------------------
def _vgg(depth, batch_norm, **kwargs):
    return VGG(VGG_CFGS[f"vgg{depth}"], batch_norm=batch_norm, **kwargs)


def vgg11(**kw): return _vgg(11, False, **kw)
def vgg11_bn(**kw): return _vgg(11, True, **kw)
def vgg13(**kw): return _vgg(13, False, **kw)
def vgg13_bn(**kw): return _vgg(13, True, **kw)
def vgg16(**kw): return _vgg(16, False, **kw)
def vgg16_bn(**kw): return _vgg(16, True, **kw)
def vgg19(**kw): return _vgg(19, False, **kw)
def vgg19_bn(**kw): return _vgg(19, True, **kw)  # <- phiên bản được chọn


if __name__ == "__main__":
    m = vgg19_bn(num_classes=27)
    x = torch.randn(2, 3, 224, 224)
    p = m.predict_proba(x)
    print(m)
    print("Output:", p.shape, "| tổng xác suất mỗi ảnh:", p.sum(1))
    print("Tham số:", sum(t.numel() for t in m.parameters()))
