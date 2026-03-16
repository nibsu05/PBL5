import os
import torch
import torch.nn as nn
from torchvision import datasets, transforms
from torch.utils.data import DataLoader
import matplotlib.pyplot as plt
import numpy as np

# We need the MobileNetV2 architecture defined exactly as in train.py to load the weights
def _make_divisible(v, divisor=8, min_value=None):
    if min_value is None:
        min_value = divisor
    new_v = max(min_value, int(v + divisor / 2) // divisor * divisor)
    if new_v < 0.9 * v:
        new_v += divisor
    return new_v

class ConvBNReLU(nn.Sequential):
    def __init__(self, in_planes, out_planes, kernel_size=3, stride=1, groups=1):
        padding = (kernel_size - 1) // 2
        super(ConvBNReLU, self).__init__(
            nn.Conv2d(in_planes, out_planes, kernel_size, stride, padding, groups=groups, bias=False),
            nn.BatchNorm2d(out_planes),
            nn.ReLU6(inplace=True)
        )

class InvertedResidual(nn.Module):
    def __init__(self, inp, oup, stride, expand_ratio):
        super(InvertedResidual, self).__init__()
        self.stride = stride
        assert stride in [1, 2]

        hidden_dim = int(round(inp * expand_ratio))
        self.use_res_connect = self.stride == 1 and inp == oup

        layers = []
        if expand_ratio != 1:
            layers.append(ConvBNReLU(inp, hidden_dim, kernel_size=1))
        layers.extend([
            ConvBNReLU(hidden_dim, hidden_dim, stride=stride, groups=hidden_dim),
            nn.Conv2d(hidden_dim, oup, 1, 1, 0, bias=False),
            nn.BatchNorm2d(oup),
        ])
        self.conv = nn.Sequential(*layers)

    def forward(self, x):
        if self.use_res_connect:
            return x + self.conv(x)
        else:
            return self.conv(x)

class MobileNetV2(nn.Module):
    def __init__(self, num_classes=1000, width_mult=1.0):
        super(MobileNetV2, self).__init__()
        block = InvertedResidual
        input_channel = 32
        last_channel = 1280

        inverted_residual_setting = [
            [1, 16, 1, 1], [6, 24, 2, 2], [6, 32, 3, 2], [6, 64, 4, 2],
            [6, 96, 3, 1], [6, 160, 3, 2], [6, 320, 1, 1],
        ]

        input_channel = _make_divisible(input_channel * width_mult)
        self.last_channel = _make_divisible(last_channel * max(1.0, width_mult))
        features = [ConvBNReLU(3, input_channel, stride=2)]
        
        for t, c, n, s in inverted_residual_setting:
            output_channel = _make_divisible(c * width_mult)
            for i in range(n):
                stride = s if i == 0 else 1
                features.append(block(input_channel, output_channel, stride, expand_ratio=t))
                input_channel = output_channel
                
        features.append(ConvBNReLU(input_channel, self.last_channel, kernel_size=1))
        self.features = nn.Sequential(*features)

        self.classifier = nn.Sequential(
            nn.Dropout(0.2),
            nn.Linear(self.last_channel, num_classes),
        )

    def forward(self, x):
        x = self.features(x)
        x = nn.functional.adaptive_avg_pool2d(x, (1, 1))
        x = torch.flatten(x, 1)
        x = self.classifier(x)
        return x

def imshow(inp, title=None):
    """Imshow for Tensor."""
    inp = inp.numpy().transpose((1, 2, 0))
    mean = np.array([0.485, 0.456, 0.406])
    std = np.array([0.229, 0.224, 0.225])
    inp = std * inp + mean
    inp = np.clip(inp, 0, 1)
    plt.imshow(inp)
    if title is not None:
        title_color = 'green' if title.startswith('Pred: ') and title.split('Pred: ')[1].split(' |')[0] == title.split('True: ')[1] else 'red'
        plt.title(title, color=title_color)
    plt.axis('off')

def test_and_visualize(model_path='best_mobilenetv2.pth', data_dir=r"c:\Users\Admin\Desktop\pbl5\data"):
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Using device for testing: {device}")

    test_transforms = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
    ])

    test_dataset = datasets.ImageFolder(os.path.join(data_dir, 'test'), transform=test_transforms)
    test_loader = DataLoader(test_dataset, batch_size=32, shuffle=True, num_workers=2)
    classes = test_dataset.classes
    num_classes = len(classes)

    model = MobileNetV2(num_classes=num_classes)
    model.load_state_dict(torch.load(model_path, map_location=device, weights_only=True))
    model = model.to(device)
    model.eval()

    criterion = nn.CrossEntropyLoss()
    
    test_loss = 0.0
    test_corrects = 0
    total_test = 0
    
    # Store some specific predictions
    visualize_images = []
    visualize_preds = []
    visualize_labels = []

    print("Evaluating over test dataset...")
    
    with torch.no_grad():
        for i, (inputs, labels) in enumerate(test_loader):
            inputs_device = inputs.to(device)
            labels_device = labels.to(device)

            outputs = model(inputs_device)
            loss = criterion(outputs, labels_device)
            _, preds = torch.max(outputs, 1)

            test_loss += loss.item() * inputs_device.size(0)
            test_corrects += torch.sum(preds == labels_device.data)
            total_test += inputs_device.size(0)
            
            # Store up to 16 images for visualization
            if len(visualize_images) < 16:
                for j in range(inputs.size(0)):
                    if len(visualize_images) < 16:
                        visualize_images.append(inputs[j])
                        visualize_preds.append(preds[j].cpu().item())
                        visualize_labels.append(labels[j].cpu().item())

    test_epoch_loss = test_loss / total_test
    test_epoch_acc = test_corrects.double() / total_test
    print(f"Test Loss: {test_epoch_loss:.4f} Acc: {test_epoch_acc:.4f}")
    
    # Visualize the stored images
    fig = plt.figure(figsize=(15, 12))
    for i in range(len(visualize_images)):
        ax = plt.subplot(4, 4, i + 1)
        pred_label = classes[visualize_preds[i]]
        true_label = classes[visualize_labels[i]]
        imshow(visualize_images[i], title=f'Pred: {pred_label} | True: {true_label}')
        
    plt.tight_layout()
    plt.savefig('test_visualization.png')
    print("Test visualization saved as 'test_visualization.png'")
    
if __name__ == '__main__':
    test_and_visualize()
