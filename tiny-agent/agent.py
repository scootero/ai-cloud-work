"""
A tiny AI agent. The whole idea fits on one screen:

    1. Send the conversation to Claude.
    2. Claude either answers, or asks to use a tool.
    3. If it asked for a tool, we run it and send back the result.
    4. Go back to step 1. Stop when Claude answers.

That loop IS the agent. Everything else is just tools.
"""

import ast
import datetime
import operator
import os
import pathlib

import anthropic

# Pick the brain. Set LOCAL_MODEL to use a free AI running on this computer.
#   LOCAL_MODEL=qwen2.5:3b python tiny-agent/agent.py   -> local AI (Ollama)
#   python tiny-agent/agent.py                          -> Claude (needs a key)
LOCAL_MODEL = os.environ.get("LOCAL_MODEL")
if LOCAL_MODEL:
    client = anthropic.Anthropic(base_url="http://localhost:11434", api_key="local")
else:
    client = anthropic.Anthropic()  # reads your key / sign-in automatically
NOTES = pathlib.Path("notes.txt")
MAX_STEPS = 10  # safety stop so it can never loop forever


# ---------------------------------------------------------------
# THE TOOLS: plain Python functions the AI is allowed to call.
# ---------------------------------------------------------------

def calculator(expression: str) -> str:
    """Safely do math like '12 * (3 + 4)'."""
    ops = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
           ast.Div: operator.truediv, ast.Pow: operator.pow, ast.USub: operator.neg}

    def calc(node):
        if isinstance(node, ast.Constant):
            return node.value
        if isinstance(node, ast.BinOp):
            return ops[type(node.op)](calc(node.left), calc(node.right))
        if isinstance(node, ast.UnaryOp):
            return ops[type(node.op)](calc(node.operand))
        raise ValueError("only numbers and + - * / ** allowed")

    return str(calc(ast.parse(expression, mode="eval").body))


def get_today() -> str:
    """Return today's date."""
    return datetime.date.today().isoformat()


def save_note(text: str) -> str:
    """Add a line to notes.txt."""
    with NOTES.open("a") as f:
        f.write(text + "\n")
    return "saved"


def read_notes() -> str:
    """Read everything in notes.txt."""
    return NOTES.read_text() if NOTES.exists() else "(no notes yet)"


TOOL_FUNCTIONS = {
    "calculator": calculator,
    "get_today": get_today,
    "save_note": save_note,
    "read_notes": read_notes,
}

# The "menu" we show Claude: name, what it does, what inputs it takes.
TOOLS_MENU = [
    {"name": "calculator", "description": "Do exact math.",
     "input_schema": {"type": "object",
                      "properties": {"expression": {"type": "string"}},
                      "required": ["expression"]}},
    {"name": "get_today", "description": "Get today's date.",
     "input_schema": {"type": "object", "properties": {}}},
    {"name": "save_note", "description": "Save a note for later.",
     "input_schema": {"type": "object",
                      "properties": {"text": {"type": "string"}},
                      "required": ["text"]}},
    {"name": "read_notes", "description": "Read all saved notes.",
     "input_schema": {"type": "object", "properties": {}}},
]


# ---------------------------------------------------------------
# ONE AI CALL: send the conversation, get the next reply.
# ---------------------------------------------------------------

def ask_ai(messages):
    if LOCAL_MODEL:
        return client.messages.create(
            model=LOCAL_MODEL, max_tokens=4000, tools=TOOLS_MENU, messages=messages)
    return client.beta.messages.create(
        model="claude-opus-5-5",
        max_tokens=16000,
        output_config={"effort": "low"},          # quick + cheap for a demo
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",                      # if a request is declined, retry on a backup model
        tools=TOOLS_MENU,
        messages=messages,
    )


# ---------------------------------------------------------------
# THE LOOP: this is the whole agent.
# ---------------------------------------------------------------

def run_agent(task: str) -> None:
    messages = [{"role": "user", "content": task}]

    for step in range(1, MAX_STEPS + 1):
        print(f"\n🔁 Step {step}: asking {LOCAL_MODEL or 'Claude'}...")
        response = ask_ai(messages)
        messages.append({"role": "assistant", "content": response.content})

        # Claude is finished: print its answer and stop.
        if response.stop_reason != "tool_use":
            answer = "".join(b.text for b in response.content if b.type == "text")
            print(f"\n✅ Final answer:\n{answer or '(stopped: ' + str(response.stop_reason) + ')'}")
            return

        # Claude asked for one or more tools: run each one.
        results = []
        for block in response.content:
            if block.type != "tool_use":
                continue
            print(f"   🛠  AI wants: {block.name}({block.input})")
            try:
                output = TOOL_FUNCTIONS[block.name](**block.input)
                is_error = False
            except Exception as e:
                output, is_error = f"Error: {e}", True
            print(f"   📦 Result: {output}")
            results.append({"type": "tool_result", "tool_use_id": block.id,
                            "content": output, "is_error": is_error})

        # Hand all the results back to Claude, then loop again.
        messages.append({"role": "user", "content": results})

    print("\n⛔ Hit the step limit. Stopping.")


if __name__ == "__main__":
    print("Tiny agent ready. Type a task (or 'quit').")
    print("Try: What's 17.5% of 2,340? Save the answer as a note, then show me my notes.")
    while True:
        try:
            task = input("\n> ").strip()
        except EOFError:  # input ended (e.g. Ctrl+D)
            break
        if task.lower() in ("quit", "exit", ""):
            break
        run_agent(task)
