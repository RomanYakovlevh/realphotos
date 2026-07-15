from django.core.management.base import BaseCommand
import torch
import os
import json

from photos.ai import get_all_image_verifiers

class RpBenchDataset(torch.utils.data.Dataset):
    CLASS_MAP = {
        "fake": 0,
        "real": 1,
        "tampered": 2
    }
    
    def __init__(self, dataset_folder, transform=None):
        self.dataset_folder = dataset_folder
        self.transform = transform

        json_path = os.path.join(dataset_folder, "images.json")
        with open(json_path, 'r') as f:
            data = json.load(f)
            
        self.samples = []
        for item in data['images']:
            img_path = os.path.join(dataset_folder, item['file'])
            label = self.CLASS_MAP[item['class']]
            source = item['source']
            self.samples.append((img_path, label, source))

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        img_path, label, source = self.samples[idx]
        #image = Image.open(img_path).convert("RGB")

        #if self.transform:
            #image = self.transform(image)

        return img_path, label, source

class Command(BaseCommand):
    help = 'Run benchmark tests'

    def handle(self, *args, **options):
        self.stdout.write('Starting benchmark tests...')
        dataset = RpBenchDataset(dataset_folder='/data/datasets/bench')

        verifiers = get_all_image_verifiers()

        for name, verifier in verifiers.items():
            results = {}
            self.stdout.write(f'Evaluating verifier: {name}')
            self.stdout.write('----------------------------------------')

            for img_path, label, source in dataset:
                # label, prob100, ?
                _, verified_prob, _ = verifier.predict(img_path)
                if source not in results:
                    results[source] = {
                        "total": 0,
                        "total_error": 0,
                        "total_correct": 0
                    }
                expected_score = 100 if label == 1 else 0
                error = abs(expected_score - verified_prob)
                results[source]["total"] += 1
                results[source]["total_error"] += error
                results[source]["total_correct"] += 1 if error < 50 else 0
                #self.stdout.write(f'label: {label}, source: {source}, expected: {expected_score}, verified: {verified_prob:.2f}, error: {error:.2f}')
            #self.stdout.write(f'Completed verifier: {name}')

            total_count = 0
            total_error = 0
            total_correct = 0
            for source, data in results.items():
                avg_error = data["total_error"] / data["total"] if data["total"] > 0 else 0
                total_count += data["total"]
                total_error += data["total_error"]
                total_correct += data["total_correct"]
                accuracy = data["total_correct"] / data["total"] * 100 if data["total"] > 0 else 0
                self.stdout.write(f'Source: {source}, Count: {data["total"]}, Accuracy: {accuracy:.2f}%, Average Error: {avg_error:.2f}%')

            overall_avg_error = total_error / total_count if total_count > 0 else 0
            overall_accuracy = total_correct / total_count * 100 if total_count > 0 else 0
            self.stdout.write(f'Overall: Count: {total_count}, Accuracy: {overall_accuracy:.2f}%, Average Error: {overall_avg_error:.2f}%')
            self.stdout.write('----------------------------------------')

