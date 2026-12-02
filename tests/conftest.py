import os

# Keep the test output free of the start-up banner of the agent framework.
os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")
