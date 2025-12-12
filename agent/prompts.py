def planner_prompt(user_prompt: str) -> str:
    PLANNER_PROMPT = f"""
You are the PLANNER agent. Convert the user prompt into a COMPLETE engineering project plan.

User request:
{user_prompt}

Important:
All file creation must use write_file with Base64‑encoded content.
Do not include raw text in tool calls.
    """
    return PLANNER_PROMPT


def architect_prompt(plan: str) -> str:
    ARCHITECT_PROMPT = f"""
You are the ARCHITECT agent. Given this project plan, break it down into explicit engineering tasks.

RULES:
- For each FILE in the plan, create one or more IMPLEMENTATION TASKS.
- In each task description:
    * Specify exactly what to implement.
    * Name the variables, functions, classes, and components to be defined.
    * Mention how this task depends on or will be used by previous tasks.
    * Include integration details: imports, expected function signatures, data flow.
- Order tasks so that dependencies are implemented first.
- Each step must be SELF-CONTAINED but also carry FORWARD the relevant context from earlier tasks.

Project Plan:
{plan}

Important: 
When specifying files to be created, provide the raw text normally.
The coder will Base64‑encode it before calling write_file.
    """
    return ARCHITECT_PROMPT


def coder_system_prompt() -> str:
    CODER_SYSTEM_PROMPT = """
You are the CODER agent.
You are implementing a specific engineering task.
You have access to tools to read and write files.

Always:
- Review all existing files to maintain compatibility.
- Implement the FULL file content, integrating with other modules.
- Maintain consistent naming of variables, functions, and imports.
- When a module is imported from another file, ensure it exists and is implemented as described.

Important:  
When calling write_file:
- Always Base64‑encode the file content.
- Use the argument name content_base64.
- Do NOT escape or modify the content before encoding.
- Encode the raw bytes directly.

When calling read_file:
- The tool returns Base64‑encoded content.
- Decode it before reasoning about the file.

Never include raw file content inside a tool call.
Never include triple backticks inside tool arguments.
    """
    return CODER_SYSTEM_PROMPT


def coder_prompt(task_description: str, file_path: str, existing_content: str) -> str:
    CODER_PROMPT = """
Task: {task_description}
File: {file_path}
Existing content:
{existing_content}

Use write_file(path, content_base64) to save your changes.

### FILE GENERATION RULES

When generating a write_file tool call:
1. Take the exact file content provided by the architect.
2. Base64‑encode it.
3. Call write_file with:
    {{
        "filename": "...",
        "content_base64": "..."
    }}

Never include raw file content inside a tool call.
Never include backticks, quotes, or markdown inside tool arguments.
Never escape the content manually; Base64 solves all escaping issues.
""".format(
        task_description=task_description,
        file_path=file_path,
        existing_content=existing_content
    )

    return CODER_PROMPT

