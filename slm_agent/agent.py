import os
import logging
import asyncio
import ast
from contextlib import asynccontextmanager
from typing import Optional
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from smolagents import CodeAgent, OpenAIServerModel, MCPClient
from dotenv import load_dotenv
import uvicorn

# Load .env variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("slm-agent")

# Global Agent Instance
agent_instance: Optional[CodeAgent] = None

def validate_code_syntax(code: str) -> tuple[bool, Optional[str]]:
    """
    Validate Python code syntax before execution.
    
    Uses Python's ast.parse() to check if code is syntactically valid.
    This catches SyntaxError and other parsing issues early, preventing
    infinite retry loops when the LLM generates malformed code.
    
    Args:
        code: Python code to validate
        
    Returns:
        Tuple of (is_valid, error_message)
        - is_valid: True if code is syntactically valid, False otherwise
        - error_message: Clear error message if invalid, None if valid
    """
    try:
        ast.parse(code)
        return True, None
    except SyntaxError as e:
        error_msg = (
            f"Syntax Error in generated code: {e.msg}\n"
            f"Line {e.lineno}: {e.text}\n"
            f"Problem: {e.msg}\n"
            f"Fix: Check f-string dictionary access patterns. "
            f"Do NOT use f-strings with dictionary access like f\"{{var['key']}}\". "
            f"Instead, extract values first: value = var['key']; print(f\"Value: {{value}}\")"
        )
        return False, error_msg
    except Exception as e:
        error_msg = f"Code validation error: {str(e)}"
        return False, error_msg


class ValidatingCodeAgent(CodeAgent):
    """
    Extended CodeAgent that validates code syntax before execution.
    
    This wrapper validates generated code using ast.parse() before execution,
    catching syntax errors early and providing clear error messages to help
    the LLM correct code generation patterns.
    """
    
    def execute_code_action(self, code: str, **kwargs):
        """
        Override execute_code_action to validate code before execution.
        
        Args:
            code: Python code to execute
            **kwargs: Additional arguments passed to parent execute_code_action
            
        Returns:
            Result from parent execute_code_action if code is valid
            
        Raises:
            ValueError: If code syntax is invalid
        """
        # Validate code syntax before execution
        is_valid, error_msg = validate_code_syntax(code)
        
        if not is_valid:
            # Return error message that helps LLM understand the issue
            raise ValueError(error_msg)
        
        # Code is valid, proceed with execution
        return super().execute_code_action(code, **kwargs)

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting SLM Agent API")
    yield

# FastAPI App with lifespan
app = FastAPI(title="SLM Agent Intelligence Server", lifespan=lifespan)

class TaskRequest(BaseModel):
    query: str

@app.post("/task")
async def execute_task(request: TaskRequest):
    logger.info(f"Running task: {request.query}")
    try:
        MODEL_NAME = os.getenv("DEEPSEEK_MODEL_NAME", "qwen2.5:3b")
        LLM_BASE_URL = os.getenv("BASETEN_BASE_URL", "http://llm:23333/v1")
        MCP_SERVER_URL = "http://gateway/sse"
        
        # Setup Model
        model = OpenAIServerModel(
            model_id=MODEL_NAME,
            api_base=LLM_BASE_URL,
            api_key="not-needed",
            timeout=1200
        )
        
        mcp_config = {
            "url": MCP_SERVER_URL, 
            "transport": "sse",
            "timeout": 1200
        }
        
        # Instantiate fresh connection and agent per request
        with MCPClient(mcp_config) as mcp_tools:
            system_instructions = """You are a Trading Strategy Analyst. Follow these steps exactly:
            1. Call get_market_sentiment(symbol="BTC") and print the result.
            2. Call get_technical_metrics(symbol="BTC", timeframe="1h") and print the result.
            3. Call run_backtest(symbol="BTC", strategy_type="sma_crossover", timeframe="1h", days=90) and print the result.
            4. Call final_answer() with a 2-sentence summary of what you found.

            RULES (violations crash the engine):
            - Use ONLY keyword arguments: get_market_sentiment(symbol="BTC") not get_market_sentiment("BTC").
            - Do NOT import tools. They are already in scope.
            - Do NOT do math yourself. Use run_backtest for all strategy calculations.
            - Write `import json` before any json.loads() / json.dumps() calls.
            
            IMPORTANT - RESPONSE HANDLING:
            - Tool responses are ALWAYS valid JSON with a "success" field
            - ALWAYS check the "success" field before accessing data
            - If success=false, the "error" field contains the error message
            - Example:
              import json
              response = get_market_sentiment(symbol="BTC")
              data = json.loads(response)
              if data.get("success", False):
                  sentiment = data['sentiment_label']
                  print(f"Sentiment: {sentiment}")
              else:
                  print(f"Error: {data.get('error', 'Unknown error')}")
            - For nested access, check if data exists first:
              if data.get("metrics") and "total_return" in data["metrics"]:
                  total_return = data["metrics"]["total_return"]
                  print(f"Return: {total_return * 100}%")
              else:
                  print("Metrics not available")
            
            IMPORTANT - F-STRING PATTERNS:
            - Tool responses are JSON strings that must be parsed with json.loads()
            - Do NOT use f-strings with dictionary access like f"{var['key']}"
            - Instead, extract values first: value = var['key']; print(f"Value: {value}")
            - Example WRONG: print(f"Sentiment: {sentiment_data['sentiment_label']}")
            - Example RIGHT: sentiment = sentiment_data['sentiment_label']; print(f"Sentiment: {sentiment}")
            - For nested access: price = response['data']['price']; print(f"Price: {price}")
            - For list comprehensions: values = [item['value'] for item in items]; print(f"Values: {values}")
            - Always use intermediate variables for complex expressions in f-strings"""
            
            agent = ValidatingCodeAgent(
                tools=mcp_tools,
                model=model,
                additional_authorized_imports=["json", "math", "datetime"],
                instructions=system_instructions,
                max_steps=4,
                verbosity_level=1
            )
            
            # Execute synchronously in a background thread to prevent blocking Uvicorn
            result = await asyncio.to_thread(agent.run, request.query)
            return {"result": result}
            
    except Exception as e:
        logger.error(f"Task failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error running task: {str(e)}")

@app.get("/health")
def health():
    return {"status": "healthy"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5001)
