from owuipipe.client import OpenWebUIClient
from owuipipe.config import Config

MODEL = "mistral:latest"

config = Config.from_env()

with OpenWebUIClient(config) as client:
    answer = client.chat(
        prompt="Explain recursion in exactly two sentences.",
        model=MODEL,
    )

print(answer)
