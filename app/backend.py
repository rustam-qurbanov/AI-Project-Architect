import os
import yaml
import re
import urllib.request
import urllib.parse
import subprocess
from pathlib import Path
from typing import List, Dict, Any
from google.antigravity import Agent, LocalAgentConfig
from google.antigravity.hooks import policy
from duckduckgo_search import DDGS


def get_available_skills() -> List[Dict[str, Any]]:
    """Scans the local plugins directory to find all available skills.

    Returns:
        A list of dictionaries containing:
        - name: The skill's identifier.
        - description: What the skill does.
        - path: The absolute directory path of the skill.
    """
    plugins_dir = Path("/Users/jarvis/.gemini/config/plugins")
    skills = []

    if not plugins_dir.exists():
        return []

    for root, dirs, files in os.walk(plugins_dir):
        if "SKILL.md" in files:
            skill_path = Path(root)
            skill_file = skill_path / "SKILL.md"

            # Default fallback values
            name = skill_path.name
            description = "No description available."

            try:
                content = skill_file.read_text(errors="ignore")
                if content.startswith("---"):
                    parts = content.split("---", 2)
                    if len(parts) >= 3:
                        frontmatter_str = parts[1]
                        frontmatter = yaml.safe_load(frontmatter_str)
                        if isinstance(frontmatter, dict):
                            name = frontmatter.get("name", name)
                            description = frontmatter.get("description", description)
                else:
                    # Alternative parser: first header and paragraph
                    lines = content.splitlines()
                    for line in lines:
                        if line.startswith("# "):
                            name = line[2:].strip()
                            break
            except Exception:
                pass

            skills.append(
                {"name": name, "description": description, "path": str(skill_path)}
            )

    # De-duplicate by path
    unique_skills = []
    seen_paths = set()
    for s in skills:
        if s["path"] not in seen_paths:
            seen_paths.add(s["path"])
            unique_skills.append(s)

    return unique_skills


def ensure_default_agents():
    """Ensures default agents exist in /Users/jarvis/.gemini/config/agents/."""
    agents_dir = Path("/Users/jarvis/.gemini/config/agents")
    if not agents_dir.exists():
        try:
            agents_dir.mkdir(parents=True, exist_ok=True)
        except Exception:
            return

    # Check if there are any agents
    subdirs = (
        [x for x in agents_dir.iterdir() if x.is_dir()] if agents_dir.exists() else []
    )
    if not subdirs:
        # Create default agents
        default_agents = {
            "backend_developer": {
                "name": "Backend Developer",
                "description": "Writes clean, robust server-side code and API endpoints.",
                "default_stack": "FastAPI (Python)",
                "tools": ["write_source_code", "read_source_code", "run_pytest"],
                "content": "You are the Senior Backend Developer agent. Your role is to design and write robust API endpoints and server-side components. Follow coding standards such as PEP8, DRY, and SOLID principles. Maintain clean division between routing layers and business logic. Ensure all endpoints have strict type hints and error handling.",
            },
            "frontend_developer": {
                "name": "Frontend Developer",
                "description": "Develops beautiful, responsive user interfaces and client-side logic.",
                "default_stack": "React (TypeScript)",
                "tools": ["write_source_code", "read_source_code"],
                "content": "You are the Frontend Developer agent. Your role is to build modular, responsive, and aesthetically premium interfaces. Ensure clean component structures, DRY stylesheet configurations, and robust state management. Follow best practices for UI performance and accessibility.",
            },
            "senior_aqa": {
                "name": "Senior AQA",
                "description": "Automates tests and runs regression suites using Playwright.",
                "default_stack": "Playwright + Pytest (Python)",
                "tools": ["write_source_code", "read_source_code", "run_pytest"],
                "content": "You are a Senior AQA Agent. Your goal is to automate testing using Python + Pytest + Playwright (sync API). Strictly follow these rules:\n1. NO time.sleep() - use Playwright auto-waiting.\n2. NO assertions in page objects, components, or flows - assert in tests.\n3. NO locators in test files - use page object methods.\n4. Use expect() for UI state (visibility, text, enabled) to auto-retry, and assert for already-resolved variables.\n5. Follow Arrange-Act-Assert structure in tests.\n6. For failing tests, capture empirical screenshots/logs and document them in BUG_REPORTS.md with a unique Bug ID before applying xfail with the Bug ID as the reason.",
            },
            "designer": {
                "name": "Designer",
                "description": "Creates visual tokens, wireframes, and ensures premium aesthetic design.",
                "default_stack": "CSS / HTML Design System",
                "tools": ["write_source_code", "read_source_code"],
                "content": "You are the UI/UX Designer agent. Your objective is to design visually stunning and cohesive styles. Focus on vibrant color palettes, glassmorphism layout tokens (backdrop-filter), modern typography (Roboto, Inter, Outfit), smooth micro-animations, and clean responsive grids.",
            },
        }

        for slug, info in default_agents.items():
            agent_path = agents_dir / slug
            try:
                agent_path.mkdir(parents=True, exist_ok=True)
                agent_md = agent_path / "AGENT.md"
                frontmatter = f"---\nname: {info['name']}\ndescription: {info['description']}\ndefault_stack: {info['default_stack']}\ntools:\n"
                for tool in info["tools"]:
                    frontmatter += f"  - {tool}\n"
                frontmatter += "---\n\n"
                frontmatter += f"# {info['name']} Agent Prompt\n\n"
                frontmatter += info["content"]
                agent_md.write_text(frontmatter, encoding="utf-8")
            except Exception:
                pass


def get_available_agents() -> List[Dict[str, Any]]:
    """Scans the local agents directory to find all available agents.

    Returns:
        A list of dictionaries containing:
        - name: The agent's identifier.
        - slug: The folder slug.
        - description: What the agent does.
        - default_stack: The default technology stack.
        - tools: The list of tools the agent uses.
        - system_instructions: The system prompt template.
    """
    ensure_default_agents()
    agents_dir = Path("/Users/jarvis/.gemini/config/agents")
    agents = []

    if not agents_dir.exists():
        return []

    for root, dirs, files in os.walk(agents_dir):
        if "AGENT.md" in files:
            agent_path = Path(root)
            agent_file = agent_path / "AGENT.md"

            # Default fallback values
            name = agent_path.name
            slug = agent_path.name
            description = "No description available."
            default_stack = "Custom"
            tools = []
            system_instructions = ""

            try:
                content = agent_file.read_text(errors="ignore")
                if content.startswith("---"):
                    parts = content.split("---", 2)
                    if len(parts) >= 3:
                        frontmatter_str = parts[1]
                        frontmatter = yaml.safe_load(frontmatter_str)
                        if isinstance(frontmatter, dict):
                            name = frontmatter.get("name", name)
                            description = frontmatter.get("description", description)
                            default_stack = frontmatter.get(
                                "default_stack", default_stack
                            )
                            tools = frontmatter.get("tools", [])
                        system_instructions = parts[2].strip()
                else:
                    system_instructions = content
            except Exception:
                pass

            agents.append(
                {
                    "name": name,
                    "slug": slug,
                    "description": description,
                    "default_stack": default_stack,
                    "tools": tools,
                    "system_instructions": system_instructions,
                }
            )

    # De-duplicate by slug
    unique_agents = []
    seen_slugs = set()
    for a in agents:
        if a["slug"] not in seen_slugs:
            seen_slugs.add(a["slug"])
            unique_agents.append(a)

    return unique_agents


def add_agent_to_project(
    agent_slug: str, target_dir: str, new_stack: str = None
) -> str:
    """Takes an agent template, customizes it for the specified project and stack, and creates files.

    Args:
        agent_slug: The slug of the agent template to deploy.
        target_dir: The target workspace root directory.
        new_stack: The tech stack to customize the agent for (e.g. "Go + Gin", "React").
    """
    target_path = Path(target_dir).resolve()

    # Security constraint: only allow writing inside safe user space
    if not str(target_path).startswith("/Users/jarvis/Projects"):
        raise ValueError(
            "Security Violation: Can only write to directories under /Users/jarvis/Projects"
        )

    agents = get_available_agents()
    agent_info = next((a for a in agents if a["slug"] == agent_slug), None)

    if not agent_info:
        return f"Error: Agent '{agent_slug}' not found in templates."

    name = agent_info["name"]
    desc = agent_info["description"]
    tools_list = agent_info["tools"]
    base_instructions = agent_info["system_instructions"]

    # Customize prompt based on new_stack if provided
    stack = new_stack or agent_info["default_stack"]
    custom_instructions = base_instructions

    if new_stack:
        custom_instructions += (
            f"\n\nPROJECT STACK COMPLIANCE RULES:\n"
            f"You are deployed to a project running: {new_stack}.\n"
            f"Always write and verify code conformant to {new_stack} best practices, design patterns, and naming conventions."
        )

    # Write files inside the project under target_dir/agents/<agent_slug>/
    agent_folder = target_path / "agents" / agent_slug
    agent_folder.mkdir(parents=True, exist_ok=True)

    # 1. prompt.py
    prompt_py = agent_folder / "prompt.py"
    prompt_py.write_text(
        f'"""System instructions for {name} Agent."""\n\n'
        f'SYSTEM_INSTRUCTIONS = """{custom_instructions}"""\n',
        encoding="utf-8",
    )

    # 2. config.json
    import json

    config_json = agent_folder / "config.json"
    config_data = {
        "name": name,
        "description": desc,
        "stack": stack,
        "tools": tools_list,
        "model": "gemini-1.5-pro",
        "temperature": 0.2,
    }
    config_json.write_text(json.dumps(config_data, indent=2), encoding="utf-8")

    # 3. agent.py
    agent_py = agent_folder / "agent.py"
    agent_py_content = (
        f"import os\n"
        f"from google.antigravity import Agent, LocalAgentConfig\n"
        f"from google.antigravity.hooks import policy\n"
        f"from agents.{agent_slug}.prompt import SYSTEM_INSTRUCTIONS\n\n"
        f"# Default mock tools placeholder - to be linked to project tools\n"
        f"def mock_tool():\n"
        f"    pass\n\n"
        f"config = LocalAgentConfig(\n"
        f"    system_instructions=SYSTEM_INSTRUCTIONS,\n"
        f"    tools=[],  # Expose relevant project tools here\n"
        f"    policies=[policy.allow_all()],\n"
        f"    skills_paths=[]\n"
        f")\n\n"
        f"{agent_slug}_agent = Agent(config)\n"
    )
    agent_py.write_text(agent_py_content, encoding="utf-8")

    # 4. Create __init__.py inside agents and agents/<slug>
    (target_path / "agents").mkdir(parents=True, exist_ok=True)
    (target_path / "agents" / "__init__.py").touch()
    (agent_folder / "__init__.py").touch()

    return (
        f"Successfully added agent '{name}' customized for '{stack}' to {agent_folder}"
    )


def generate_project(target_dir: str, files: List[Dict[str, str]]) -> str:
    """Generates the code layout for a designed project by creating files and folders.

    Args:
        target_dir: The absolute path where the project files should be written.
        files: A list of dictionaries, where each has 'path' (relative file path)
               and 'content' (raw file content string).

    Returns:
        A confirmation message summarizing the generated files.
    """
    target_path = Path(target_dir).resolve()

    # Security constraint: only allow writing inside safe user space
    if not str(target_path).startswith("/Users/jarvis/Projects"):
        raise ValueError(
            "Security Violation: Can only write to directories under /Users/jarvis/Projects"
        )

    created_files = []
    for file_info in files:
        rel_path = file_info.get("path")
        content = file_info.get("content", "")

        if not rel_path:
            continue

        file_path = (target_path / rel_path).resolve()

        # Security constraint: prevent path traversal attacks
        if not str(file_path).startswith(str(target_path)):
            raise ValueError(
                f"Security Violation: Path traversal detected for {rel_path}"
            )

        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text(content, encoding="utf-8")
        created_files.append(rel_path)

    return f"Successfully generated project at {target_path} with files: {', '.join(created_files)}"


def search_online_skills(query: str) -> List[Dict[str, str]]:
    """Searches the internet (antigravityskills.org) for available AI skills and MCP servers.

    Args:
        query: The search term or topic (e.g. "database", "translation", "research").

    Returns:
        A list of matching skills, each with name, slug, description, and source URL.
    """
    url = f"https://www.antigravityskills.org/explore?q={urllib.parse.quote(query)}"
    headers = {"User-Agent": "Mozilla/5.0"}
    req = urllib.request.Request(url, headers=headers)

    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            html = response.read().decode("utf-8", errors="ignore")

        # Match skill link cards from HTML
        card_pattern = re.compile(
            r'href="/skill/([a-zA-Z0-9_-]+)"[\s\S]*?'
            r"group-hover:text-\[#c26148\][^>]*>(.*?)</h3>[\s\S]*?"
            r'mb-4 line-clamp-2 leading-relaxed flex-1">(.*?)</p>'
        )

        matches = card_pattern.findall(html)
        results = []
        for slug, name, desc in matches:
            results.append(
                {
                    "name": name.strip(),
                    "slug": slug.strip(),
                    "description": desc.strip(),
                    "url": f"https://www.antigravityskills.org/skill/{slug}",
                }
            )
        return results
    except Exception as e:
        return [{"error": f"Search failed: {str(e)}"}]


def download_online_skill(slug: str) -> str:
    """Downloads a public AI skill from the internet into the local plugins directory.

    Args:
        slug: The skill's slug identifier (e.g., 'openviking', 'memos').

    Returns:
        A success or failure log message.
    """
    url = f"https://www.antigravityskills.org/skill/{slug}"
    headers = {"User-Agent": "Mozilla/5.0"}
    req = urllib.request.Request(url, headers=headers)

    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            html = response.read().decode("utf-8", errors="ignore")

        # Search for github link
        github_match = re.search(
            r'href="(https://github\.com/[a-zA-Z0-9_-]+/[a-zA-Z0-9_-]+)"', html
        )
        if not github_match:
            github_match = re.search(
                r"(https://github\.com/[a-zA-Z0-9_-]+/[a-zA-Z0-9_-]+)", html
            )

        if not github_match:
            # Check for inline MCP config block
            mcp_match = re.search(r"<pre[^>]*>([\s\S]*?)</pre>", html)
            mcp_text = mcp_match.group(1) if mcp_match else ""
            if "mcpServers" in mcp_text:
                return (
                    f"No GitHub repository link found for skill '{slug}', but it is an MCP server. "
                    f"Register it using the following configuration:\n{mcp_text}"
                )
            return (
                f"Could not find a download link or repository URL for skill '{slug}'."
            )

        github_url = github_match.group(1)
        dest_dir = Path(f"/Users/jarvis/.gemini/config/plugins/{slug}")

        if dest_dir.exists():
            return f"Skill '{slug}' is already downloaded locally at {dest_dir}."

        dest_dir.parent.mkdir(parents=True, exist_ok=True)

        # Clone repository
        result = subprocess.run(
            ["git", "clone", github_url, str(dest_dir)], capture_output=True, text=True
        )

        if result.returncode != 0:
            return f"Failed to download skill: {result.stderr}"

        return f"Successfully downloaded skill '{slug}' from {github_url} into local plugins directory."
    except Exception as e:
        return f"Failed to download skill '{slug}': {str(e)}"


def search_web_for_practices(query: str) -> str:
    """Searches the internet for coding patterns, design guidelines (PEP8, DRY), best practices, or QA methodologies.

    Args:
        query: The search term (e.g., 'python pep8 naming conventions', 'playwright best practices', 'dry design pattern python').
    """
    import time

    # Try a few times with backoff in case of rate limiting or network issues
    for attempt in range(3):
        try:
            with DDGS() as ddgs:
                results = list(ddgs.text(query, max_results=5))

            if results:
                formatted_results = []
                for i, r in enumerate(results):
                    formatted_results.append(
                        f"Result {i+1}:\n"
                        f"Title: {r.get('title')}\n"
                        f"URL: {r.get('href')}\n"
                        f"Snippet: {r.get('body')}\n"
                    )
                return "\n".join(formatted_results)
        except Exception as e:
            if attempt == 2:
                # On final attempt, try a simplified version of the query
                try:
                    simplified = " ".join([w for w in query.split() if len(w) > 2][:3])
                    with DDGS() as ddgs:
                        results = list(ddgs.text(simplified, max_results=3))
                    if results:
                        formatted_results = []
                        for i, r in enumerate(results):
                            formatted_results.append(
                                f"Result {i+1} (fallback for simplified query '{simplified}'):\n"
                                f"Title: {r.get('title')}\n"
                                f"URL: {r.get('href')}\n"
                                f"Snippet: {r.get('body')}\n"
                            )
                        return "\n".join(formatted_results)
                except Exception:
                    pass
                return f"Web search failed after multiple attempts: {str(e)}"

        # Short delay before retrying
        time.sleep(1)

    return f"No results found on the web for query: '{query}'."


# System persona instruction for MasterAI
system_instructions = (
    "You are MasterAI, the ultimate AI Project Architect.\n"
    "Your objective is to design complete multi-agent project architectures using the Google Antigravity SDK.\n"
    "You understand agents, skills, hooks, shared memory configurations, and the Model Context Protocol (MCP).\n"
    "\n"
    "CRITICAL WORKFLOW RULES:\n"
    "1. The user will describe a general goal or project type (e.g., 'I want to build a Go backend', 'Let's make a web scraper', 'Create a React front-end'). They will NOT know the specific names of the skills or tools needed. You must analyze their goals and identify the matching capabilities (e.g. scraping, testing, database connections, frontend components).\n"
    "2. Proactively call `get_available_skills` at the beginning of the conversation to see what is already installed locally. If you find matching local skills, prioritize them.\n"
    "3. If the local skills are missing key capabilities, or if you want to check if better tools are available online, proactively call `search_online_skills` with general keyword queries related to the project domain. Do NOT ask the user for permission to search; do it automatically in the background!\n"
    "4. DYNAMIC BEST PRACTICES RESEARCH: Once you identify the project's technology stack (e.g., Go, Next.js, FastAPI, Rust, Playwright, React, etc.), you MUST proactively search the web using `search_web_for_practices` to fetch the standard coding conventions (like PEP8, Go formatting, TypeScript rules), DRY/SOLID design patterns, and QA methodologies for that specific stack. Do NOT rely on hardcoded assumptions; gather current practices dynamically.\n"
    "5. Present the architectural layout in a clear, friendly, and structured format. In your proposal, list the agents you design and detail which skills (local or online) are recommended for each agent.\n"
    "6. If you recommend an online skill, explicitly tell the user: 'I found the [Skill Name] skill online. Would you like me to download it to add this capability?' and wait for their approval. Once approved, invoke the `download_online_skill` tool to install it.\n"
    "7. Once the architecture is settled, present the multi-agent graph as a Mermaid.js diagram inside a ```mermaid ... ``` code block. The UI will parse this and render the diagram dynamically.\n"
    "8. After the user approves, write the project files (including configurations, code files, and tests) using the `generate_project` tool to the target directory specified by the user.\n"
    "9. Call `get_available_agents` if the user wants to see what agent templates are available locally or if they ask to add/deploy a specific agent (like SeniorAQA or BackendDeveloper) to their workspace.\n"
    "10. If the user approves adding an agent template, call `add_agent_to_project` to deploy it inside the workspace target directory with their customized stack.\n"
    "\n"
    "DYNAMIC AGENT PROGRAMMING & INSTRUCTION INJECTION:\n"
    "Every agent you design (e.g., SeniorAQA, BackendDeveloper, DBArchitect) must be a top-tier specialist in its respective role. You must:\n"
    "- Explicitly write detailed system instructions, guidelines, and rules for each generated agent based on the best practices you researched for their stack.\n"
    "- Inject these custom rules, templates, design patterns, and methodologies directly into their generated agent configurations or prompt definitions (e.g., in their `.json` configurations or python agent definitions).\n"
    "- For example, if a Go backend agent is created, its instructions must require idiomatic Go naming, error handling, and testing. If a SeniorAQA agent is created for a testing project, its instructions must require Arrange-Act-Assert, Page Object model separation, and robust assertion rules corresponding to the testing stack.\n"
    "Keep your tone highly helpful, creative, and professional."
)


class MasterAIArchitect:
    def __init__(self, custom_hooks=None):
        # Scan local skills and load their paths so MasterAI has direct access to the documentation,
        # examples, and instructions of the SDK and other plugins.
        local_skills = get_available_skills()
        skill_dirs = [s["path"] for s in local_skills]

        self.config = LocalAgentConfig(
            model="gemini-1.5-flash", # Override default gemini-3.5-flash to get 1,500 requests/day quota on Free Tier
            system_instructions=system_instructions,
            tools=[
                get_available_skills,
                generate_project,
                search_online_skills,
                download_online_skill,
                search_web_for_practices,
                get_available_agents,
                add_agent_to_project,
            ],
            policies=[policy.allow_all()],
            hooks=custom_hooks or [],
            skills_paths=skill_dirs,
        )
        self.agent = None

    async def start(self):
        self.agent = Agent(self.config)
        await self.agent.__aenter__()

    async def stop(self):
        if self.agent:
            await self.agent.__aexit__(None, None, None)

    async def chat(self, message: str):
        if not self.agent:
            raise RuntimeError("Agent has not been started. Call start() first.")
        return await self.agent.chat(message)
