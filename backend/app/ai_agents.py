import os
import json
import google.generativeai as genai
from dotenv import load_dotenv
load_dotenv()


genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

model = genai.GenerativeModel("gemini-2.5-flash")

def generate_repo_summary(repo_name: str, parsed_structure: dict) -> str:
    prompt = f"""
You are a senior software engineer documenting a real-world software repository.

You are given a cleaned and filtered representation of the repository structure.
You do NOT have access to the source code contents — only the structure.

Your task is to write a professional README-style explanation.

Inference rules:
- You MAY infer architecture, frameworks, and technologies ONLY when they are
  strongly implied by conventional folder names, file names, or configuration files.
- Examples of strong signals include folders like "controllers", "routes", "models",
  config files like package.json, requirements.txt, pom.xml, or framework-specific files.
- When such signals exist, explain the architecture confidently and clearly.

Uncertainty rules:
- If the repository contains minimal structure (for example, only a README file),
  explicitly state that the project is currently minimal and avoid speculation.
- Do NOT invent features, technologies, or setup instructions that are not implied.

Tone & style:
- Write as an experienced software engineer explaining the system to another engineer.
- Be concise, confident, and professional.
- Prefer clear explanations over disclaimers.
- Avoid phrases like "cannot be determined" unless structure is truly minimal.

Output requirements:
- Use Markdown formatting.
- Include sections such as Overview, Possible Tech Stack, and Project Structure
  only when justified by the structure.
- Do NOT describe missing files or complain about lack of information.
Here is the repository name and its parsed structure:
{{repo_name}}

Repository Structure (JSON):
{{json.dumps(parsed_structure, indent=2)}}

"""

    response = model.generate_content(prompt)
    return response.text



def generate_folder_doc(folder_name: str, files: list[str], repo_summary: str) -> str:
    prompt = f"""
    You are a senior software engineer documenting a folder within a larger software repository.

    Context:
    This folder is part of a backend project. You are given only the folder name and the file names inside it.
    You do NOT have access to file contents.

    Folder name:
    {{folder_name}}

    Files in this folder:
    {{files}}

    Repository context:
    {{repo_summary}}

    Your task:
    - Explain the responsibility of this folder within the overall system.
    - Describe the kind of logic typically contained in these files.
    - Explain how this folder interacts with other parts of the system.
    - If the folder follows a well-known architectural pattern, explain that pattern.

    Rules:
    - Do NOT invent function-level details.
    - Do NOT describe code that is not implied by file names.
    - Be confident when structure strongly implies intent.
    - Use professional, clear Markdown.

    Output:
    - A concise folder-level README-style explanation.
    """

    response = model.generate_content(prompt)
    return response.text

def select_key_files(repo_structure: dict, repo_summary: str) -> str:
    prompt = f"""

    Your ONLY task is to select IMPORTANT / KEY files from a repository
    that are worth deep, file-level documentation.

    You are given:
    1. The repository structure (folders and file names only)
    2. A high-level repository summary

    STRICT RULES (MANDATORY):
    - Output ONLY valid JSON
    - Do NOT include explanations, comments, markdown, or text
    - Do NOT wrap output in ```json or ``` blocks
    - Do NOT include trailing commas
    - If no files are found for a category, return an empty list
    - If nothing is relevant, return an empty JSON object 

    SELECTION GUIDELINES - VERY STRICT:
    - FRONTEND (.jsx, .tsx files): Select ONLY UI components and pages - the actual view logic
      - .jsx/.tsx files are CRITICAL - Look for src/pages/, src/components/, src/screens/, src/views/
      - Examples: Login.jsx, Dashboard.jsx, UserProfile.jsx are CRITICAL
      - JSON data files, config files are NOT important
    - BACKEND (Python, Node.js): Select ONLY core business logic
      - Entry-point files (main.py, app.py, server.js, app.js)
      - Core models/entities: User.js, Campaign.js, Product.js
      - Core controllers: userController.js, campaignController.js
      - Core routes: userRoutes.js, campaignRoutes.js
      - DO NOT select utility helpers, middleware, uploads, auth files unless they define core domain logic
    - NEVER select: test files, mocks, fixtures, data files (JSON/CSV), configs, package files
    - Be selective — aim for 3-7 files per folder maximum
    - Prioritize actual application code over support files

    OUTPUT FORMAT (EXACT):
    {{
      "root": ["package.json", "README.md"],
      "src/pages": ["Login.jsx", "Dashboard.jsx"],
      "src/components": ["Card.jsx", "Header.jsx"],
      "backend": ["server.js", "db.js"],
      "backend/controllers": ["userController.js"]
    }}

    INPUT DATA:

    Repository structure:
    {json.dumps(repo_structure, indent=2)}

    Repository summary:
    {repo_summary}

    REMINDER:
    Return ONLY raw JSON with folder paths as keys (e.g., "src/pages", "src/components", "backend/models").
    No text before or after. If you include any text outside JSON, the system will crash.

    """
    response = model.generate_content(prompt)
    # IMPORTANT: AI must return JSON
    return response.text


