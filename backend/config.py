from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # OpenAI
    openai_api_key: str
    openai_chat_model: str = "gpt-4.1-mini"
    openai_embedding_model: str = "text-embedding-3-small"

    # Supabase
    supabase_url: str
    supabase_key: str          # service_role key (solo backend)
    supabase_bucket: str = "documents"

    # Auth
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 480

    # RAG
    chunk_size: int = 800
    chunk_overlap: int = 100
    top_k_chunks: int = 6
    similarity_threshold: float = 0.30

    class Config:
        env_file = ".env"


settings = Settings()
