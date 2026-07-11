import os
from groq import Groq

client = Groq(api_key=os.getenv('GROQ_API_KEY'),timeout=30.0,max_retries=2)

def generate_response(system_prompt: str,messages: list,temperature: float = 0.7,max_tokens: int = 1000
):
    
    full_messages = [
        {"role": "system", "content": system_prompt},
        *messages
    ]
    
    try:
        response = client.chat.completions.create(
            model="llama3-70b-8192",
            messages=full_messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=False
        )
        return response.choices[0].message.content
    
    except Exception as e:
        print(f"LLM generation failed [{type(e).__name__}]: {e}")
        raise