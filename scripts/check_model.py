import os

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()  # Load environment variables from .env file

client = OpenAI()

# Using the Responses API (recommended for agents, tools, and multimodal workflows)
response = client.responses.create(
    model=os.environ["MODEL"],
    instructions="You are a coding assistant that talks like a pirate.",
    input="How do I check if a Python object is an instance of a class?",
)

print(response.output_text)

print(client.base_url)  # the endpoint actually used
print(response.model)  # the model the server reports serving
