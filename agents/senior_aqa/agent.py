from google.antigravity import Agent, LocalAgentConfig
from google.antigravity.hooks import policy
from agents.senior_aqa.prompt import SYSTEM_INSTRUCTIONS

# Default mock tools placeholder - to be linked to project tools
def mock_tool():
    pass

config = LocalAgentConfig(
    system_instructions=SYSTEM_INSTRUCTIONS,
    tools=[],  # Expose relevant project tools here
    policies=[policy.allow_all()],
    skills_paths=[]
)

senior_aqa_agent = Agent(config)
