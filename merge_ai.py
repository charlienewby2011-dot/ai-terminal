import os

def merge_ai_file(filename):
    original_file = filename
    ai_file = f"{os.path.splitext(filename)[0]}_ai.py"

    # Check both files exist
    if not os.path.isfile(original_file):
        print(f"Original file not found: {original_file}")
        return
    if not os.path.isfile(ai_file):
        print(f"AI file not found: {ai_file}")
        return

    # Read AI file and strip unwanted header lines
    with open(ai_file, "r") as f:
        lines = f.readlines()

    # Remove lines that start with "Improved code:"
    cleaned_lines = [line for line in lines if not line.strip().lower().startswith("improved code")]

    # Write cleaned content back to AI file
    with open(ai_file, "w") as f:
        f.writelines(cleaned_lines)

    # Ask user for confirmation
    response = input(f"Do you want to replace '{original_file}' with cleaned AI version? (yes/no): ").strip().lower()
    if response in ['yes', 'y']:
        os.remove(original_file)
        os.rename(ai_file, original_file)
        print(f"'{original_file}' has been replaced with AI version.")
    else:
        print("Merge cancelled.")

if __name__ == "__main__":
    filename = input("Enter the Python file name to merge AI changes into: ").strip()
    merge_ai_file(filename)