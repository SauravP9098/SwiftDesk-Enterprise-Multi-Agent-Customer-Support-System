from app.db import init
from app.services.llm import respond

output = respond("you are an helpful assistant.", "what is the capital of india")
print("Response" , output)