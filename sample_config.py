# sample config.py for Villager (adjust values to your environment)
import uuid

class Master:
    # example of required interface used by Villager's scheduler.init
    @staticmethod
    def get(name):
        # return default model configuration key expected by the code
        if name == "default_model":
            return "deepseek-chat"
        raise KeyError(name)

# a consistent server UUID for tasks (or generate one)
SERVER_UUID = str(uuid.uuid4())

# MCP endpoints used by Villager (client/server sections used in mcp client)
MCP = {
    "client": {
        "base_url": "http://127.0.0.1:5173"   # where the Villager MCP client will POST
    },
    "server": {
        "kali_driver": "http://127.0.0.1:5173",
        "browser_use": False
    }
}
