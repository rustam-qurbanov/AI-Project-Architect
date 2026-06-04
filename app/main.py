import json
import logging
from pathlib import Path
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from websockets.exceptions import ConnectionClosed
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv

from app.backend import MasterAIArchitect, get_available_skills, get_available_agents
from google.antigravity.hooks import hooks
from google.antigravity import types

# Load env variables from .env if present
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("master-ai")

app = FastAPI(title="MasterAI Project Architect")

# Ensure static files directory exists before mounting
static_dir = Path(__file__).parent / "static"
static_dir.mkdir(parents=True, exist_ok=True)
(static_dir / "css").mkdir(parents=True, exist_ok=True)
(static_dir / "js").mkdir(parents=True, exist_ok=True)

app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


@app.get("/", response_class=HTMLResponse)
async def read_index():
    index_path = Path(__file__).parent / "templates" / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="index.html template not found")
    return index_path.read_text(encoding="utf-8")


@app.websocket("/ws/chat")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    logger.info("WebSocket connection established")

    # Dynamically reload env variables so users can update .env without restarting server
    load_dotenv()

    # Define dynamic hooks inside the websocket connection closure to capture tool lifecycle events.
    # This allows streaming exact tool calls and outputs straight to the specific client.

    @hooks.pre_tool_call_decide
    async def pre_tool_hook(data: types.ToolCall) -> types.HookResult:
        try:
            logger.info(f"Tool executing: {data.name}")
            await websocket.send_json(
                {"type": "tool_start", "name": data.name, "arguments": data.args}
            )
        except Exception as e:
            logger.error(f"Error in pre_tool_hook: {e}")
        return types.HookResult(allow=True)

    @hooks.post_tool_call
    async def post_tool_hook(data):
        try:
            logger.info(f"Tool execution completed: {data}")
            # Format tool output to be json serializable or readable
            result_str = str(data)
            await websocket.send_json({"type": "tool_end", "result": result_str})
        except Exception as e:
            logger.error(f"Error in post_tool_hook: {e}")

    # Set up the architect agent with our lifecycle hooks
    architect = MasterAIArchitect(custom_hooks=[pre_tool_hook, post_tool_hook])

    try:
        await architect.start()

        # On successful connection, send available skills and agents list to UI
        skills = get_available_skills()
        agents = get_available_agents()
        await websocket.send_json(
            {
                "type": "system",
                "content": "MasterAI is initialized. Let's build something amazing!",
                "skills": skills,
                "agents": agents,
            }
        )

        while True:
            # Receive input from client
            try:
                data = await websocket.receive_text()
            except (WebSocketDisconnect, ConnectionClosed):
                logger.info("WebSocket disconnected cleanly")
                break

            payload = json.loads(data)

            # Check for direct client actions
            action_type = payload.get("type")
            if action_type == "add_agent":
                slug = payload.get("slug")
                target_dir = payload.get("target_dir")
                stack = payload.get("stack")
                try:
                    from app.backend import add_agent_to_project

                    result = add_agent_to_project(slug, target_dir, stack)
                    await websocket.send_json(
                        {
                            "type": "system",
                            "content": result,
                            "agents": get_available_agents(),
                        }
                    )
                except Exception as e:
                    await websocket.send_json(
                        {
                            "type": "error",
                            "content": f"Failed to add agent to project: {str(e)}",
                        }
                    )
                continue

            prompt = payload.get("prompt")

            if not prompt:
                continue

            logger.info(f"Received prompt: {prompt}")

            try:
                # Start turn response
                response = await architect.chat(prompt)

                # 1. Stream thoughts if the model produces reasoning steps
                async for thought in response.thoughts:
                    await websocket.send_json({"type": "thought", "content": thought})

                # 2. Stream content chunks
                async for chunk in response:
                    await websocket.send_json({"type": "content", "content": chunk})

                # 3. Mark turn as complete
                await websocket.send_json({"type": "done"})
            except (WebSocketDisconnect, ConnectionClosed):
                logger.info("WebSocket disconnected during agent execution")
                break
            except Exception as e:
                logger.error(f"Error during agent chat turn: {e}")
                error_msg = str(e)
                if "Gemini API key is required" in error_msg or "API_KEY" in error_msg:
                    error_msg = (
                        "GEMINI_API_KEY is missing. Please create a .env file in the project root "
                        "containing your key: GEMINI_API_KEY=your_key.\n"
                        "You can get an API key from Google AI Studio: https://aistudio.google.com/app/api-keys"
                    )
                elif "429" in error_msg or "Quota exceeded" in error_msg or "RESOURCE_EXHAUSTED" in error_msg:
                    error_msg = (
                        "Gemini API rate limit exceeded (Quota 429). Please wait a few seconds before retrying.\n"
                        "If you are using the Free tier, it is limited to 5 requests per minute. You can get a higher quota by enabling billing in Google AI Studio."
                    )
                try:
                    await websocket.send_json({"type": "error", "content": error_msg})
                except Exception:
                    pass
    except (WebSocketDisconnect, ConnectionClosed):
        logger.info("WebSocket connection closed")
    except Exception as e:
        logger.error(f"Error in websocket loop: {e}")
        try:
            error_msg = str(e)
            if "Gemini API key is required" in error_msg or "API_KEY" in error_msg:
                error_msg = (
                    "GEMINI_API_KEY is missing. Please create a .env file in the project root "
                    "containing your key: GEMINI_API_KEY=your_key.\n"
                    "You can get an API key from Google AI Studio: https://aistudio.google.com/app/api-keys"
                )
            await websocket.send_json({"type": "error", "content": error_msg})
        except Exception:
            pass
    finally:
        await architect.stop()
        logger.info("Agent stopped and cleaned up")
