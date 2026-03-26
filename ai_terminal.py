import subprocess
from gpt4all import GPT4All
from rich.console import Console
from rich.markdown import Markdown
import os

console = Console()

# ----------------- Load Model -----------------
console.print("[green]Loading DeepSeek model...[/green]")
model = GPT4All(
    model_name="deepseek-coder-6.7b-instruct.Q4_K_M.gguf",
    model_path="C:\\Users\\charl\\AppData\\Local\\nomic.ai\\GPT4All",
    allow_download=False
)

# ----------------- Chat Memory -----------------
chat_history = [
    "You are a helpful Python coding assistant. Answer questions concisely and focus on programming."
]

# ----------------- AI Response -----------------
def ai_response(prompt: str, max_tokens: int = 200) -> str:
    chat_history.append(f"User: {prompt}")
    full_prompt = "\n".join(chat_history) + "\nAssistant:"
    response = model.generate(full_prompt, max_tokens=max_tokens)
    chat_history.append(f"Assistant: {response}")
    return response

# ----------------- AI Code Cleaning (permissive) -----------------
def clean_ai_code(suggestion: str) -> str:
    """
    Keep everything that looks like code; remove obvious explanations.
    - Keeps invalid code too (won't trigger fallback unnecessarily)
    """
    lines = suggestion.splitlines()
    cleaned = []
    for line in lines:
        # remove common explanation lines
        if line.strip().lower().startswith(
            ("this code is", "the code above", "explanation", "rewritten code", "improved code")
        ):
            continue
        # keep everything else
        cleaned.append(line)
    return "\n".join(cleaned)

# ----------------- Smart Fallback -----------------
def smart_fallback(original_code: str) -> str:
    """Generate a safe fallback for any Python file."""
    fallback = original_code.strip()
    if not fallback:
        # Empty file generic template
        fallback = (
            "def my_function(a, b):\n"
            "    # TODO: implement your function\n"
            "    return None\n\n"
            "def main():\n"
            "    a = int(input('Enter a: '))\n"
            "    b = int(input('Enter b: '))\n"
            "    result = my_function(a, b)\n"
            "    print(f'Result: {result}')\n\n"
            "if __name__ == '__main__':\n"
            "    main()"
        )
    else:
        fallback += "\n\nif __name__ == '__main__':\n    print('Script executed. (AI fallback)')"
    return fallback

# ----------------- Ensure main() -----------------
def ensure_main(code: str) -> str:
    """Add entry point only if missing."""
    if "if __name__" not in code:
        code += "\n\nif __name__ == '__main__':\n    pass\n"
    return code

# ----------------- AI Diff File -----------------
def ai_diff_files(file1: str, file2: str):
    """Compare two Python files and ask AI to summarize the changes."""
    if not os.path.isfile(file1):
        console.print(f"[red]File not found:[/red] {file1}")
        return
    if not os.path.isfile(file2):
        console.print(f"[red]File not found:[/red] {file2}")
        return

    with open(file1, "r") as f:
        old_code = f.read()
    with open(file2, "r") as f:
        new_code = f.read()

    prompt = f"""
Here are two versions of a Python script.

Original version:
{old_code}

New version:
{new_code}

Summarize the changes in terms of:
- functions added, removed, or modified
- variable name changes
- logic or computation changes
- anything else noteworthy

Provide the summary as concise bullet points.
"""
    summary = ai_response(prompt, max_tokens=400)
    console.print(Markdown(f"**AI Diff Summary:**\n{summary}\n"))

# ----------------- AI Fix File -----------------
def ai_fix_file(file_path: str, max_tokens: int = 600):
    if not os.path.isfile(file_path):
        console.print(f"[red]File not found:[/red] {file_path}")
        return

    with open(file_path, "r") as f:
        code = f.read()

    if not code.strip():
        console.print("[yellow]The file is empty.[/yellow]")

        # Ask for function name
        func_name = input("Enter main function name (default: my_function): ").strip()
        if not func_name:
            func_name = "my_function"

        # Ask for parameters
        params = input("Enter parameter names, comma separated (default: a,b): ").strip()
        if not params:
            params = "a,b"
        param_list = [p.strip() for p in params.split(",")]
        param_str = ", ".join(param_list)

        # Build generic template
        input_lines = "\n".join([f"    {p} = int(input('Enter {p}: '))" for p in param_list])
        total_line = f"    result = {func_name}({param_str})"
        print_line = "    print(f'Result: {result}')"

        cleaned_code = (
            f"def {func_name}({param_str}):\n"
            f"    # TODO: implement your function\n"
            f"    return None\n\n"
            f"def main():\n"
            f"{input_lines}\n"
            f"{total_line}\n"
            f"{print_line}\n\n"
            f"if __name__ == '__main__':\n"
            f"    main()"
        )
    else:
        # AI prompt for non-empty file
        prompt = f"""
Rewrite the following Python code following these rules:
- Keep all functions in the same file
- Include a proper main() function
- Use modern Python conventions (f-strings, type hints)
- Use clear variable names
- Ask the user for input if code involves numbers or calculations
- Remove duplicates, commented-out code, and explanations
- Return ONLY valid Python code
- Do NOT include any explanations, comments, or text outside the code

Original code:
{code}
"""
        suggestion = model.generate(prompt, max_tokens=max_tokens)
        cleaned_code = clean_ai_code(suggestion)

        # Attempt compilation, fallback if truly broken
        try:
            compile(cleaned_code, "<string>", "exec")
        except Exception:
            console.print("[yellow]AI produced invalid Python. Using smart fallback.[/yellow]")
            cleaned_code = smart_fallback(code)

        # Extra safety if empty
        if not cleaned_code.strip():
            console.print("[yellow]AI failed. Using smart fallback.[/yellow]")
            cleaned_code = smart_fallback(code)

    # Ensure main() entry point
    cleaned_code = ensure_main(cleaned_code)

    # Save AI output
    base, ext = os.path.splitext(file_path)
    new_file = f"{base}_ai{ext}"
    with open(new_file, "w") as f:
        f.write(cleaned_code)

    console.print(f"[green]AI suggestions saved to[/green] {new_file}")

    # Prompt user to merge
    merge_choice = input(f"Do you want to replace {file_path} with the AI-fixed version? (y/n): ").strip().lower()
    if merge_choice == "y":
        os.remove(file_path)
        os.rename(new_file, file_path)
        console.print(f"[green]{file_path} has been replaced with the AI-fixed version.[/green]")
    else:
        console.print(f"[yellow]Original file kept. Review AI-fixed version at {new_file}[/yellow]")

# ----------------- Main Terminal -----------------
def main():
    console.print("[bold green]Welcome to your AI Terminal![/bold green]")
    console.print("[blue]Type 'exit' to quit. Use 'ai <query>' for chat, 'ai fix <filename>' to improve Python files.[/blue]\n")

    while True:
        try:
            cmd = input(">>> ")
        except (KeyboardInterrupt, EOFError):
            console.print("\n[red]Exiting...[/red]")
            break

        if cmd.lower() == "exit":
            console.print("[red]Goodbye![/red]")
            break
        elif cmd.startswith("ai fix "):
            filename = cmd[7:].strip()
            ai_fix_file(filename)
        elif cmd.startswith("ai "):
            query = cmd[3:]
            response = ai_response(query)
            console.print(Markdown(f"**AI:** {response}\n"))
        else:
            try:
                subprocess.run(cmd, shell=True)
            except Exception as e:
                console.print(f"[red]Error:[/red] {e}")

if __name__ == "__main__":
    main()