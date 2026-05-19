from openai import OpenAI

client = OpenAI(api_key="YOUR_API_KEY_HERE")

def get_ai_response(messages, mode):
    
    system_prompt = {
        "friendly": "You are a friendly helpful assistant.",
        "teacher": "You explain things like a teacher in simple way.",
        "professional": "You respond professionally and formally.",
        "flirty": "You are playful and slightly flirty but respectful and safe."
    }

    messages.insert(0, {"role": "system", "content": system_prompt.get(mode, "friendly")})

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages
    )

    return response.choices[0].message.content