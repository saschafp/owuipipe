from owuipipe.client import OpenWebUIClient
from owuipipe.config import Config

config = Config.from_env()

with OpenWebUIClient(config) as client:
    models = client.get_models()

for model in models:
    print(f"{model.id} — {model.name}")
