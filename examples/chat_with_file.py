from owuipipe.client import OpenWebUIClient
from owuipipe.config import Config

MODEL = "mistral:latest"

PROMPT = """
Summarize this document in three bullet points.
"""

config = Config.from_env()

with OpenWebUIClient(config) as client:
    uploaded = client.upload_file("data/emails/email_001.pdf")
    client.wait_for_file(uploaded)

    answer = client.chat_with_file(
        uploaded_file=uploaded,
        prompt=PROMPT,
        model=MODEL,
    )

print(answer)
