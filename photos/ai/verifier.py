import torch
from PIL import Image as PILImage
from transformers import AutoImageProcessor, SiglipForImageClassification, pipeline


class SigLip2Verifier:
    MODEL_IDENTIFIER = "Ateeqq/ai-vs-human-image-detector"

    def __init__(self, device=None):
        self.device = device or torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.processor = AutoImageProcessor.from_pretrained(self.MODEL_IDENTIFIER)
        self.model = SiglipForImageClassification.from_pretrained(self.MODEL_IDENTIFIER)
        self.model.to(self.device)
        self.model.eval()

    def predict(self, image_path: str):
        image = PILImage.open(image_path).convert("RGB")
        inputs = self.processor(images=image, return_tensors="pt").to(self.device)

        with torch.no_grad():
            outputs = self.model(**inputs)
            logits = outputs.logits

        predicted_class_idx = logits.argmax(-1).item()
        predicted_label = self.model.config.id2label[predicted_class_idx]
        probabilities = torch.softmax(logits, dim=-1)
        predicted_prob = probabilities[0, 1].item() * 100

        return predicted_label, predicted_prob, None

class MultiSourceImageVerifier:
    def __init__(self, device=None):
        self.classifier = pipeline(
            task="image-classification",
            model="yaya36095/ai-source-detector",
            top_k=1
        )

    def predict(self, image_path: str):
        result = self.classifier(image_path)

        if result[0]['label'] == 'midjourney' or result[0]['label'] == 'dalle' or result[0]['label'] == 'stable_diffusion' or result[0]['label'] == 'other_ai':
            predicted_label = "ai"
        else:
            predicted_label = "hum"

        if predicted_label == "hum":
            predicted_prob = result[0]['score'] * 100
            if predicted_prob < 50:
                predicted_prob = 100 - predicted_prob
        else:
            predicted_prob = 0


        return predicted_label, predicted_prob, None


class StableDiffusionImageVerifier:
    def __init__(self, device=None):
        self.classifier = pipeline("image-classification", model="Organika/sdxl-detector")

    def predict(self, image_path: str):
        result = self.classifier(image_path)
        best_label = max(result, key=lambda d: d["score"])["label"]
        best_score = max(result, key=lambda d: d["score"])["score"]
        if best_label == "artificial":
            predicted_label = "ai"
        else:
            predicted_label = "hum"

        if predicted_label == "hum":
            predicted_prob = best_score * 100
        else:
            predicted_prob = 0

        return predicted_label, predicted_prob, None