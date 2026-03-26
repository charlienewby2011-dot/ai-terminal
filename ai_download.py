from gpt4all import GPT4All

# This tells Python to download Mini Orca (around 1.98GB) if it isn't cached yet
model = GPT4All("orca-mini-3b-gguf2-q4_0.gguf")

# Test
print(model.generate("Explain how a Python for loop works", max_tokens=100))