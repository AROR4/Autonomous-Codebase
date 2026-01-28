import json
from app.celery_app import celery_app
from app.redis_client import redis_client
from app.ai_agents import (
    generate_repo_summary,
    generate_folder_doc,
    select_key_files

)
from git import Repo
import os
import shutil

BASE_DIR = "/tmp/autodoc"

IGNORE_DIRS = {
    ".git", "node_modules", "__pycache__", "venv",
    "dist", "build", ".next", ".cache", "assets"
}

ALLOWED_EXTENSIONS = {
    ".js", ".ts", ".jsx", ".tsx", ".py", ".java", ".go", ".md", ".json"
}


def is_allowed_file(filename: str) -> bool:
    return any(filename.endswith(ext) for ext in ALLOWED_EXTENSIONS)


@celery_app.task(bind=True)
def process_repo(self, job_id: str, github_url: str):
    try:
        # -----------------------------
        # 1. Mark job as processing
        # -----------------------------
        redis_client.set(job_id, "PROCESSING")

        # -----------------------------
        # 2. Prepare directories
        # -----------------------------
        job_dir = os.path.join(BASE_DIR, job_id)
        repo_dir = os.path.join(job_dir, "repo")
        docs_dir = os.path.join(job_dir, "generated_docs")

        if os.path.exists(job_dir):
            shutil.rmtree(job_dir)

        os.makedirs(repo_dir, exist_ok=True)
        os.makedirs(docs_dir, exist_ok=True)

        # -----------------------------
        # 3. Clone repository
        # -----------------------------
        Repo.clone_from(github_url, repo_dir)

        # -----------------------------
        # 4. Parse repository structure
        # -----------------------------
        repo_structure = parse_repository(repo_dir)

        redis_client.set(
            job_id,
            f"PARSED ({len(repo_structure['root_files'])} root files, "
            f"{len(repo_structure['folders'])} folders)"
        )

        # -----------------------------
        # 5. Generate repo-level README
        # -----------------------------
        redis_client.set(job_id, "GENERATING_REPO_README")

        repo_name = github_url.rstrip("/").split("/")[-1].replace(".git", "")

        repo_readme = generate_repo_summary(
            repo_name=repo_name,
            parsed_structure=repo_structure
        )

        repo_readme_path = os.path.join(docs_dir, "README.md")
        with open(repo_readme_path, "w") as f:
            f.write(repo_readme)

        # -----------------------------
        # 6. Generate folder-level docs
        # -----------------------------
        for folder_name, folder_data in repo_structure["folders"].items():
            redis_client.set(job_id, f"DOCUMENTING_{folder_name.upper()}")

            files = folder_data.get("files", [])

            folder_doc = generate_folder_doc(
                folder_name=folder_name,
                files=files,
                repo_summary=repo_readme
            )

            folder_doc_path = os.path.join(
                docs_dir, f"{folder_name}.md"
            )

            with open(folder_doc_path, "w") as f:
                f.write(folder_doc)


                # -----------------------------
        # 7. AI-based Key File Selection
        # -----------------------------
        redis_client.set(job_id, "SELECTING_KEY_FILES")

        key_files = select_key_files(
            repo_structure=repo_structure,
            repo_summary=repo_readme
        )

        print("Selected key files:", key_files)

        key_files_path = os.path.join(docs_dir, "key_files.json")
        with open(key_files_path, "w") as f:
            json.dump(key_files, f, indent=2)


     
        redis_client.set(job_id, "key files selected")

    except Exception as e:
        redis_client.set(job_id, "FAILED")
        raise e


def parse_repository(repo_dir: str):
    structure = {
        "root_files": [],
        "folders": {}
    }

    for root, dirs, files in os.walk(repo_dir):
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]

        relative_root = os.path.relpath(root, repo_dir)

def parse_repository(repo_dir: str):
    structure = {
        "root_files": [],
        "folders": {}
    }

    for root, dirs, files in os.walk(repo_dir):
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS]

        relative_root = os.path.relpath(root, repo_dir)

        # Root-level files
        if relative_root == ".":
            for file in files:
                if is_allowed_file(file):
                    structure["root_files"].append(file)
            continue

        # Folder-level grouping with full path
        folder_path = relative_root.replace(os.sep, "/")
        
        if folder_path not in structure["folders"]:
            structure["folders"][folder_path] = {"files": []}

        for file in files:
            if is_allowed_file(file):
                structure["folders"][folder_path]["files"].append(file)

    return structure
