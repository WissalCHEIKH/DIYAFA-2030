# hello.py
from dotenv import load_dotenv
load_dotenv()
from agents import Agent, Runner

agent = Agent(name="Test", instructions="Réponds en une phrase.", model="gpt-4o-mini")
result = Runner.run_sync(agent, "Dis bonjour à l'équipe DAR DIYAFA en Darija.")
print(result.final_output)
