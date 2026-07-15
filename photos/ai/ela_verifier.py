import os
import time
import torch
import torch.nn as nn
import numpy as np
from PIL import Image, ImageChops

from io import BytesIO
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile

class IMDModel(nn.Module):
    def __init__(self):
        super(IMDModel, self).__init__()
        self.maxpool = nn.MaxPool2d(kernel_size=2)
        self.relu = nn.ReLU()
        self.down_conv1 = nn.Sequential(
            nn.Conv2d(3, 64, kernel_size=3),
            nn.BatchNorm2d(64),
            self.maxpool,
            self.relu
        )
        self.down_conv2 = nn.Sequential(
            nn.Conv2d(64, 16, kernel_size=3),
            nn.BatchNorm2d(16),
            self.maxpool,
            self.relu
        )
        self.linear = nn.Sequential(
            nn.Linear(16*30*30, 1024),
            nn.BatchNorm1d(1024),
            self.relu,
            nn.Linear(1024, 64),
            nn.BatchNorm1d(64),
            self.relu,
            nn.Linear(64, 2),
            nn.Softmax(dim=1)
        )

    def forward(self, x):
        d1 = self.down_conv1(x)
        d2 = self.down_conv2(d1)
        d2 = d2.view(d2.size(0), -1)
        out = self.linear(d2)
        return out

class ELAVerifier:
    def __init__(self, model_path=None, device=None):
        self.device = device or torch.device("cuda" if torch.cuda.is_available() else "cpu")

        if model_path is None:
            # Get the directory where this file is located
            current_dir = os.path.dirname(os.path.abspath(__file__))
            self.model_path = os.path.join(current_dir, 'model_c1.pth')
        else:
            self.model_path = model_path
        
        print(f"Loading ELA model from: {self.model_path}")
        
        # Check if file exists
        if not os.path.exists(self.model_path):
            raise FileNotFoundError(f"Model file not found: {self.model_path}")
        
        
        # Load the model
        import __main__
        __main__.IMDModel = IMDModel
        torch.serialization.add_safe_globals([IMDModel])
        self.model = torch.load(self.model_path, map_location=self.device, weights_only=False)
        self.model.to(self.device)
        self.model.eval()
        
        # ELA settings
        self.ela_scale = 5
        self.threshold = 0.7

    def ELA(self, img_path, scale=5):
        original = Image.open(img_path).convert("RGB")
        temp_buf = BytesIO()
        original.save(temp_buf, format="JPEG", quality=90)
        temp_buf.seek(0)

        temporary = Image.open(temp_buf)
        
        diff = ImageChops.difference(original, temporary)
        d = diff.load()
        width, height = diff.size
        
        for x in range(width):
            for y in range(height):
                d[x, y] = tuple(min(255, k * scale) for k in d[x, y])
        
        ela_buf = BytesIO()
        diff.save(ela_buf, format="JPEG")
        ela_buf.seek(0)

        base_name = os.path.splitext(os.path.basename(img_path))[0]
        filename = f"ela/{base_name}_{int(time.time()*1000)}.jpg"

        saved_path = default_storage.save(filename, ContentFile(ela_buf.getvalue()))

        return saved_path

    def predict(self, image_path):
        try:
            # Generate ELA image
            ela_path = self.ELA(image_path, scale=self.ela_scale)
            
            # Prepare image for model
            with default_storage.open(ela_path, "rb") as f:
                img = Image.open(f).resize((128, 128))

            img = np.array(img, dtype=np.float32).transpose(2, 0, 1) / 255.0
            img = np.expand_dims(img, axis=0)
            img_tensor = torch.from_numpy(img).to(self.device)

            # Run inference
            with torch.no_grad():
                out = self.model(img_tensor)
                probs = torch.softmax(out, dim=1).cpu().numpy()[0]
            label = "hum" if probs[1] >= self.threshold else "ai"
            confidence = probs[1] * 100

            return label, confidence, ela_path

        except Exception as e:
            print(f"ELA verifier error: {e}")
            return "ai", 0.0

    