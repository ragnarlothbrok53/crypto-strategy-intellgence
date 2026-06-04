# Mock FastMCP for testing

class FastMCP:
    def __init__(self, name):
        self.name = name
        self.tools = []
        self.resources = []
    
    def tool(self):
        def decorator(func):
            self.tools.append(func)
            return func
        return decorator
    
    def resource(self, path):
        def decorator(func):
            self.resources.append((path, func))
            return func
        return decorator
    
    def sse_app(self):
        return None
