import torch
import timm
from PIL import Image as PILImage
from torchvision import transforms
import torchvision.transforms.functional as F

class RpCnnVerifier:
    MODEL_IDENTIFIER = "metalis/fakedetect_effnetb0"

    def __init__(self, device=None):
        self.device = "cpu"
        self.model = timm.create_model(f"hf_hub:{self.MODEL_IDENTIFIER}", pretrained=True)
        self.model.to(self.device)
        self.model.eval()

    def predict(self, image_path: str):
        image = PILImage.open(image_path).convert("RGB")

        max_size = 1024

        preprocess = transforms.Compose([
            transforms.ToTensor(),
            transforms.Normalize([0.5]*3, [0.5]*3)
        ])
        img = preprocess(image)

        _, h, w = img.shape
        scale = min(max_size / h, max_size / w, 1.0)
        new_h, new_w = int(h * scale), int(w * scale)
        img = F.resize(img, [new_h, new_w])
        print(f"RPCNN new shape: {img.shape}")

        _, h, w = img.shape

        img = img.unsqueeze(0).to(self.device)
        print(f"RPCNN input shape: {img.shape}")

        with torch.no_grad():
            outputs = self.model(img)
            logits = outputs

        labels = ["fake", "real", "tampered"]
        predicted_class_idx = logits.argmax(-1).item()
        predicted_label = labels[predicted_class_idx]
        probabilities = torch.softmax(logits, dim=-1)
        print(f'RPCNN probs {[f"{p:.3f}" for p in probabilities[0].cpu().tolist()]}')
        print(f"RPCNN Predicted class index: {predicted_class_idx}")
        #predicted_prob = probabilities[0, predicted_class_idx].item() * 100
        # for now, use the probability of "real" class only (because its treated as a score)
        predicted_prob = probabilities[0, 1].item() * 100

        return predicted_label, predicted_prob, None
