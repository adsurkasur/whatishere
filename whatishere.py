import os
import io
import fnmatch
import csv

def get_smart_default_ignores(target_dir):
    """Dynamically determine sensible default ignore patterns based on project files."""
    base_ignores = [
        ".git", ".svn", ".hg",
        ".idea", ".vscode",
        ".DS_Store", "Thumbs.db"
    ]
    
    smart_ignores = list(base_ignores)
    
    def exists(name):
        return os.path.exists(os.path.join(target_dir, name))
    
    # Python project detection
    is_python = (
        any(exists(f) for f in ["pyproject.toml", "requirements.txt", "setup.py", "Pipfile", "environment.yml", ".venv", "venv", "__pycache__"]) or
        any(fname.endswith(".py") for fname in os.listdir(target_dir) if os.path.isfile(os.path.join(target_dir, fname)))
    )
    if is_python:
        smart_ignores.extend(["__pycache__", ".venv*", "venv*", "env*", ".pytest_cache", ".mypy_cache", "*.pyc", "*.pyo", "*.egg-info", "dist", "build"])

    # Node.js / Web project detection
    is_node = (
        any(exists(f) for f in ["package.json", "package-lock.json", "yarn.lock", "pnpm-lock.yaml", "bun.lockb", "node_modules"])
    )
    if is_node:
        smart_ignores.extend(["node_modules", ".next", ".nuxt", ".svelte-kit", ".turbo", "dist", "build"])

    # Rust project detection
    if exists("Cargo.toml"):
        smart_ignores.append("target")

    # Go project detection
    if exists("go.mod"):
        smart_ignores.extend(["vendor", "bin"])

    # Java / Kotlin project detection
    if any(exists(f) for f in ["pom.xml", "build.gradle", "build.gradle.kts", ".gradle"]):
        smart_ignores.extend([".gradle", "target", "build"])

    # PHP project detection
    if exists("composer.json"):
        smart_ignores.append("vendor")

    # Deduplicate while preserving order
    deduped = []
    for item in smart_ignores:
        if item not in deduped:
            deduped.append(item)
            
    return deduped

def is_ignored(name, ignore_patterns):
    """Check if a file or directory name matches any of the ignore patterns (supports wildcards)."""
    for pattern in ignore_patterns:
        if fnmatch.fnmatch(name, pattern) or fnmatch.fnmatch(name.lower(), pattern.lower()):
            return True
    return False

def print_guide():
    print("=" * 70)
    print("                    WHAT IS HERE - USER GUIDE")
    print("=" * 70)
    print("This tool generates a readable directory tree of any folder,")
    print("showing subdirectories and file sizes.")
    print("\nHow to use:")
    print("1. Enter target directory: Folder you want to scan.")
    print("2. Enter ignores: Items to skip (comma-separated, supports wildcards like *.log, .venv*).")
    print("3. Enter output file: Where to save the result, or 'here' to print on screen.")
    print("\nIgnore Input Examples:")
    print("  - auto, \"*.log\", \"temp*\"        <- Automatically ignored + custom wildcards")
    print("  - none                           <- Don't ignore anything")
    print("  - \"node_modules*\", \"*.tmp\"       <- Only ignore these specific patterns")
    print("\nNote: You can run this file by double-clicking it on Windows!")
    print("=" * 70 + "\n")

def write_directory_tree():
    print_guide()
    
    # Target directory
    default_dir = os.path.dirname(os.path.abspath(__file__))
    target_dir = input(f"Enter target directory to scan [default: {default_dir}]: ").strip()
    if not target_dir:
        target_dir = default_dir
    
    if not os.path.isdir(target_dir):
        print(f"Error: '{target_dir}' is not a valid directory.")
        return

    # Dynamic Smart Ignore List
    smart_default_list = get_smart_default_ignores(target_dir)
    default_ignores_str = ", ".join(smart_default_list)
    
    ignore_input = input(
        f"Enter files/folders/wildcards to ignore (comma-separated, type 'none' to ignore nothing)\n"
        f"[automatically ignored: {default_ignores_str}]: "
    ).strip()
    
    # Parse ignores
    if ignore_input.lower() == 'none':
        ignore_patterns = []
    elif not ignore_input:
        ignore_patterns = list(smart_default_list)
    else:
        try:
            reader = csv.reader([ignore_input], skipinitialspace=True)
            user_patterns = [item.strip() for item in next(reader) if item.strip()]
        except Exception:
            user_patterns = [item.strip() for item in ignore_input.split(",") if item.strip()]
            
        auto_keywords = {'default', 'auto', 'automatically ignored', 'automatically_ignored'}
        has_auto = any(p.lower() in auto_keywords for p in user_patterns)
        
        user_patterns = [p for p in user_patterns if p.lower() not in auto_keywords]
        
        if has_auto:
            combined = smart_default_list + user_patterns
        else:
            combined = user_patterns
            
        deduped = []
        for item in combined:
            if item not in deduped:
                deduped.append(item)
        ignore_patterns = deduped

    # Output file
    default_output = "whatishere.txt"
    output_file = input(f"Enter output filename [default: {default_output}, type 'here' to show on screen]: ").strip()
    if not output_file:
        output_file = default_output
        
    # Resolve relative output path relative to target_dir
    if output_file.lower() != 'here' and not os.path.isabs(output_file):
        output_file = os.path.join(target_dir, output_file)
        
    # Automatically ignore script name and output file (if not 'none')
    if ignore_input.lower() != 'none':
        script_name = os.path.basename(__file__)
        if script_name not in ignore_patterns:
            ignore_patterns.append(script_name)
        if output_file.lower() != 'here':
            out_name = os.path.basename(output_file)
            if out_name not in ignore_patterns:
                ignore_patterns.append(out_name)

    print(f"\nScanning directory: {target_dir}...")
    print(f"Ignoring patterns: {', '.join(ignore_patterns) if ignore_patterns else 'none'}")

    if output_file.lower() != 'here':
        print(f"Writing structure to: {output_file}...")

    try:
        output_buffer = io.StringIO()
        output_buffer.write(f"Directory: {target_dir}\n")
        output_buffer.write(f"Ignored patterns: {', '.join(ignore_patterns) if ignore_patterns else 'none'}\n")
        output_buffer.write("=" * 60 + "\n\n")

        for dirpath, dirnames, filenames in os.walk(target_dir):
            # Filter out ignored directories in-place to prevent os.walk from descending into them
            dirnames[:] = [d for d in dirnames if not is_ignored(d, ignore_patterns)]

            # Calculate relative depth
            rel_path = os.path.relpath(dirpath, target_dir)
            depth = 0 if rel_path == "." else rel_path.count(os.sep) + 1
            indent = "    " * depth

            # Folder name
            folder_name = os.path.basename(dirpath) if rel_path != "." else os.path.basename(target_dir)
            output_buffer.write(f"{indent}[{folder_name}/]\n")

            # Filter and sort files
            filenames = [file for file in filenames if not is_ignored(file, ignore_patterns)]
            filenames.sort()

            # Files inside the folder
            sub_indent = "    " * (depth + 1)
            for filename in filenames:
                filepath = os.path.join(dirpath, filename)
                try:
                    size = os.path.getsize(filepath)
                    output_buffer.write(f"{sub_indent}{filename}  ({size:,} bytes)\n")
                except OSError:
                    output_buffer.write(f"{sub_indent}{filename}  (size unknown)\n")

        # Save or print the output
        if output_file.lower() == 'here':
            print("\n" + "=" * 60)
            print(output_buffer.getvalue().strip())
            print("=" * 60)
        else:
            with open(output_file, "w", encoding="utf-8") as f:
                f.write(output_buffer.getvalue())
            print(f"\nDone! Directory structure successfully saved to: {output_file}")
            
    except Exception as e:
        print(f"\nAn error occurred: {e}")

if __name__ == "__main__":
    while True:
        try:
            write_directory_tree()
        except KeyboardInterrupt:
            print("\n\nOperation cancelled by user.")
            break
        except Exception as e:
            print(f"\nAn unexpected error occurred: {e}")
            
        print("\n" + "=" * 70)
        again = input("Do you want to perform another scan? (y/n) [default: y]: ").strip().lower()
        if again in ('n', 'no'):
            print("\nGoodbye!")
            break
        print("\n" * 3)



