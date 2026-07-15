import base64
import json
from openai import OpenAI
from django.conf import settings

client = OpenAI(api_key=settings.GPT_API_KEY)

def run_gpt_visual_verification(image_path):
    with open(image_path, "rb") as f:
        img_b64 = base64.b64encode(f.read()).decode("utf-8")

    data_url = f"data:image/jpeg;base64,{img_b64}"

    prompt = f"""
        You are an image authenticity evaluator who is supposed to find if something has been added/deleted from a photo or it has been manipulated in a different way.

        You must analyze the image and produce:
        - A realism score from 0 to 100 (0 = clearly fake, 100 = clearly authentic).
        - A short explanation what looks suspicious and what not.

        RESPONSE RULES (IMPORTANT):
        1. Respond ONLY with JSON.
        2. The JSON MUST match this exact format:
        {{
            "reason": "short explanation",
            "score_real": <number from 0 to 100>
        }}

        3. NO extra text. NO commentary outside JSON.
        4. If something seems strange, inconsistent, or obviously synthetic, reduce the score.
        5. You are NOT allowed to assume "art installation", "special effects", 
        "optical illusion", or "creative design" or "trompe-l'oeil" unless explicitly shown in the image.
        6. If the image contains ANY physically impossible feature, even if it could theoretically be artistic, score MUST be low.
        7. Look for potential AI watermarks.
        8. Analyse how realistic the action/items shown on the image are.
        9. If the image contains ANY anomalies you cannot fully explain, score MUST be below 40.
        """

    try:
        res = client.chat.completions.create(
            model="gpt-5.1-chat-latest",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": data_url}}
                    ]
                }
            ]
        )

        content = res.choices[0].message.content
        data = json.loads(content)

        return {
            "raw_score": data["score_real"],
            "reason": data["reason"]
        }

    except Exception as e:
        return {
            "raw_score": 50,  # neutral fallback
            "reason": f"GPT error: {e}"
        }
