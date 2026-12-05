class StackwardenError(Exception):
    pass


class ConfigError(StackwardenError):
    pass


class ModelError(StackwardenError):
    pass


class ToolError(StackwardenError):
    pass


class AgentError(StackwardenError):
    pass
