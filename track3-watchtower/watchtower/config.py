# Where the Watchtower server runs. Use the "Agents connect to" address server.py prints.
SERVER = "http://localhost:8800"

# How this agent shows up on the dashboard. Make it unique per laptop.
AGENT_NAME = "hermes-1"

# How long a risky call waits for a human on the dashboard before it is blocked.
# Keep this below plugins.hook_callback_timeout in ~/.hermes/config.yaml.
HUMAN_WAIT_SECONDS = 60
