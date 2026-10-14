import os
from google import genai

key = os.environ.get("GEMINI_API_KEY", "")
print("key length:", len(key), "| starts with:", key[:4])

client = genai.Client(api_key=key)
try:
   r = client.models.generate_content(model="gemini-3.8-flash", contents="say hi in one line")
   print("OK:", r.text)
except Exception as e:
    print("ERROR:", str(e)[:300])
    print("\nFlash models available on your key:")
    try:
        for m in client.models.list():
            if "flash" in m.name:
                print("  ", m.name)
    except Exception as e2:
        print("could not list models:", str(e2)[:200])