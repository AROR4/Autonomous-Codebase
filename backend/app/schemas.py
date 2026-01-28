from pydantic import BaseModel

class DocumentRequest(BaseModel):
    github_url: str
