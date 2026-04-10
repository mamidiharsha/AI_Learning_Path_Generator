from langchain_core.messages import HumanMessage
from langchain_core.runnables import RunnableConfig
from prompt import user_goal_prompt
from langgraph.prebuilt import create_react_agent
from composio import Composio
from composio_langgraph.provider import LanggraphProvider
from langchain_google_genai import ChatGoogleGenerativeAI
from typing import Optional, Any, Callable
import asyncio

cfg = RunnableConfig(recursion_limit=100)

def initialize_model(google_api_key: str) -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        google_api_key=google_api_key
    )

async def setup_agent_with_tools(
    composio_api_key: str,
    google_api_key: str,
    secondary_tool: str = "Drive",
    progress_callback: Optional[Callable[[str], None]] = None
) -> Any:
    """
    Set up the agent with Composio tools (YouTube + Drive or Notion).
    
    Args:
        composio_api_key: API key from https://platform.composio.dev/
        google_api_key: Google Generative AI API key
        secondary_tool: Either "Drive" or "Notion"
        progress_callback: Function to call for progress updates
    """
    try:
        if progress_callback:
            progress_callback("Setting up agent with Composio tools... ✅")
        
        # Initialize Composio SDK with Langgraph provider
        composio_client = Composio(provider=LanggraphProvider(), api_key=composio_api_key)

        if progress_callback:
            progress_callback("Creating Composio tool router session... ✅")

        # Enable the toolkits for this session
        selected_toolkits = ["youtube"]
        if secondary_tool == "Drive":
            selected_toolkits.append("google-drive")
        else:
            selected_toolkits.append("notion")

        session = composio_client.tool_router.create(
            user_id="default_user",
            toolkits=selected_toolkits,
            manage_connections=False,
        )

        if progress_callback:
            progress_callback("Getting tools from Composio session... ✅")

        tools = session.tools()

        if progress_callback:
            progress_callback("Creating AI agent... ✅")

        # Create agent with initialized model
        mcp_orch_model = initialize_model(google_api_key)
        agent = create_react_agent(mcp_orch_model, tools)
        
        if progress_callback:
            progress_callback("Setup complete! Starting to generate learning path... ✅")
        
        return agent
    except Exception as e:
        print(f"Error in setup_agent_with_tools: {str(e)}")
        raise

def run_agent_sync(
    composio_api_key: str,
    google_api_key: str,
    secondary_tool: str = "Drive",
    user_goal: str = "",
    progress_callback: Optional[Callable[[str], None]] = None
) -> dict:
    """
    Synchronous wrapper for running the agent with Composio.
    
    Args:
        composio_api_key: Composio platform API key
        google_api_key: Google Generative AI API key
        secondary_tool: "Drive" or "Notion"
        user_goal: Learning goal from user
        progress_callback: Function for progress updates
    """
    async def _run():
        try:
            agent = await setup_agent_with_tools(
                composio_api_key=composio_api_key,
                google_api_key=google_api_key,
                secondary_tool=secondary_tool,
                progress_callback=progress_callback
            )
            
            # Combine user goal with prompt template
            learning_path_prompt = "User Goal: " + user_goal + "\n" + user_goal_prompt
            
            if progress_callback:
                progress_callback("Generating your learning path...")
            
            # Run the agent
            result = await agent.ainvoke(
                {"messages": [HumanMessage(content=learning_path_prompt)]},
                config=cfg
            )
            
            if progress_callback:
                progress_callback("Learning path generation complete!")
            
            return result
        except Exception as e:
            print(f"Error in _run: {str(e)}")
            raise

    # Run in new event loop
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(_run())
    finally:
        loop.close()
