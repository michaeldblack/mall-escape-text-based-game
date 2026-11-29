import os


def bundle_project_files(source_dir=".", output_file="project_bundle.txt"):
  target_extensions = (".py", ".json", ".js")
  skip_dirs = {"venv", ".venv", "__pycache__", ".git", ".idea"}

  with open(output_file, "w", encoding="utf-8") as out:
    for root, dirs, files in os.walk(source_dir):
      # Skip virtual environments and hidden folders
      dirs[:] = [d for d in dirs if d not in skip_dirs]

      for filename in sorted(files):
        if filename.endswith(target_extensions):
          filepath = os.path.join(root, filename)
          out.write(f"{'=' * 60}\n")
          out.write(f"FILE: {filepath}\n")
          out.write(f"{'=' * 60}\n\n")

          with open(filepath, "r", encoding="utf-8") as infile:
            out.write(infile.read())
            out.write("\n\n")


if __name__ == "__main__":
  bundle_project_files()
  print("Done! Created project_bundle.txt")