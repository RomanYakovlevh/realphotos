import random

def run_verification_checks(image_path):
    # random function to test 
    score = random.randint(0, 100)
    passed = score >= 70

    print(f"Verified {image_path}: score={score}, passed={passed}")
    return score, passed
