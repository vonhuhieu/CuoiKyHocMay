from __future__ import annotations
import math
import torch
from torch import nn

class ChannelAttention(nn.Module):
    """Shared MLP trên global average/max pooling, xuất B x C x 1 x 1."""
    def __init__(self, channels, reduction=16):
        super().__init__()
        hidden=max(1,channels//reduction)
        self.avg=nn.AdaptiveAvgPool2d(1); self.max=nn.AdaptiveMaxPool2d(1)
        self.mlp=nn.Sequential(nn.Conv2d(channels,hidden,1,bias=False),nn.ReLU(inplace=True),
                               nn.Conv2d(hidden,channels,1,bias=False))
    def forward(self,x):
        return torch.sigmoid(self.mlp(self.avg(x))+self.mlp(self.max(x)))

class SpatialAttention(nn.Module):
    """Tạo spatial mask B x 1 x H x W."""
    def __init__(self,kernel=7):
        super().__init__()
        self.conv=nn.Conv2d(2,1,kernel,padding=kernel//2,bias=False)
    def forward(self,x):
        z=torch.cat((x.mean(dim=1,keepdim=True),x.amax(dim=1,keepdim=True)),dim=1)
        return torch.sigmoid(self.conv(z))

class CBAM(nn.Module):
    def __init__(self,channels,reduction=16):
        super().__init__(); self.channel=ChannelAttention(channels,reduction); self.spatial=SpatialAttention(7)
    def forward(self,x):
        x=x*self.channel(x)
        return x*self.spatial(x)

class DropPath(nn.Module):
    def __init__(self,p=0.):
        super().__init__(); self.p=float(p)
        if not 0<=self.p<1: raise ValueError('drop_path must be in [0,1)')
    def forward(self,x):
        if not self.training or self.p==0: return x
        keep=1-self.p
        mask=x.new_empty((x.shape[0],)+(1,)*(x.ndim-1)).bernoulli_(keep)
        return x*mask/keep

class Bottle2neckCBAM(nn.Module):
    """Res2Net v1b multi-scale bottleneck + CBAM trước residual addition."""
    expansion=4
    def __init__(self,in_channels,planes,stride=1,base_width=26,scale=4,stage=False,drop_path=0.):
        super().__init__()
        self.width=math.floor(planes*base_width/64); self.scale=scale; self.stage=stage
        width=self.width
        self.conv1=nn.Conv2d(in_channels,width*scale,1,bias=False); self.bn1=nn.BatchNorm2d(width*scale)
        self.branches=nn.ModuleList([nn.Sequential(nn.Conv2d(width,width,3,stride=stride,padding=1,bias=False),
                                                   nn.BatchNorm2d(width),nn.ReLU(inplace=True)) for _ in range(scale-1)])
        self.tail_pool=nn.AvgPool2d(3,stride=stride,padding=1) if stage else nn.Identity()
        self.conv3=nn.Conv2d(width*scale,planes*4,1,bias=False); self.bn3=nn.BatchNorm2d(planes*4)
        self.cbam=CBAM(planes*4); self.drop_path=DropPath(drop_path); self.relu=nn.ReLU(inplace=True)
        if stride!=1 or in_channels!=planes*4:
            self.shortcut=nn.Sequential(nn.AvgPool2d(stride,stride=stride,ceil_mode=True,count_include_pad=False),
                                        nn.Conv2d(in_channels,planes*4,1,bias=False),nn.BatchNorm2d(planes*4))
        else: self.shortcut=nn.Identity()
    def forward(self,x):
        residual=self.shortcut(x)
        parts=torch.split(self.relu(self.bn1(self.conv1(x))),self.width,dim=1)
        ys=[]
        for i,branch in enumerate(self.branches):
            z=parts[i] if i==0 or self.stage else parts[i]+ys[-1]
            ys.append(branch(z))
        ys.append(self.tail_pool(parts[-1]))
        z=self.bn3(self.conv3(torch.cat(ys,dim=1)))
        return self.relu(self.drop_path(self.cbam(z))+residual)

class Res2Net50v1bCBAM(nn.Module):
    """[3,4,6,3], base width 26, scale 4, 27-class head by default."""
    def __init__(self,num_classes=27,dropout=0.30,drop_path=0.10):
        super().__init__()
        self.stem=nn.Sequential(nn.Conv2d(3,32,3,stride=2,padding=1,bias=False),nn.BatchNorm2d(32),nn.ReLU(inplace=True),
                                nn.Conv2d(32,32,3,padding=1,bias=False),nn.BatchNorm2d(32),nn.ReLU(inplace=True),
                                nn.Conv2d(32,64,3,padding=1,bias=False),nn.BatchNorm2d(64),nn.ReLU(inplace=True))
        self.maxpool=nn.MaxPool2d(3,stride=2,padding=1)
        self.in_channels=64; self.dp_rates=[drop_path*i/15 for i in range(16)]; self.block_idx=0
        self.layer1=self._stage(64,3,1); self.layer2=self._stage(128,4,2)
        self.layer3=self._stage(256,6,2); self.layer4=self._stage(512,3,2)
        self.pool=nn.AdaptiveAvgPool2d(1); self.dropout=nn.Dropout(dropout); self.fc=nn.Linear(2048,num_classes)
        self.reset_parameters()
    def _stage(self,planes,blocks,stride):
        layers=[Bottle2neckCBAM(self.in_channels,planes,stride=stride,stage=True,drop_path=self.dp_rates[self.block_idx])]
        self.in_channels=planes*4; self.block_idx+=1
        for _ in range(1,blocks):
            layers.append(Bottle2neckCBAM(self.in_channels,planes,drop_path=self.dp_rates[self.block_idx])); self.block_idx+=1
        return nn.Sequential(*layers)
    def reset_parameters(self):
        for m in self.modules():
            if isinstance(m,nn.Conv2d): nn.init.kaiming_normal_(m.weight,mode='fan_out',nonlinearity='relu')
            elif isinstance(m,nn.BatchNorm2d): nn.init.ones_(m.weight); nn.init.zeros_(m.bias)
            elif isinstance(m,nn.Linear): nn.init.normal_(m.weight,0,.01); nn.init.zeros_(m.bias)
        # Khởi tạo residual branch gần identity để ổn định train sâu.
        for m in self.modules():
            if isinstance(m,Bottle2neckCBAM): nn.init.zeros_(m.bn3.weight)
    def forward(self,x):
        x=self.maxpool(self.stem(x)); x=self.layer1(x); x=self.layer2(x); x=self.layer3(x); x=self.layer4(x)
        return self.fc(self.dropout(self.pool(x).flatten(1)))
