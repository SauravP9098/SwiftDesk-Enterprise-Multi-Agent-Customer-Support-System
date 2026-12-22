from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    aws_access_key_id: str = ''
    aws_secret_access_key: str = ''
    aws_session_token: str = ''
    aws_region : str = 'us-east-1'
    bedrock_chat_model : str = 'amazon.nova-lite-v1:0'
    bedrock_embed_model : str = 'amazon.titan-embed-text-v2:0'
    pinecone_api_key : str = ''
    pinecone_index: str = ''
    pinecone_cloud : str = ''
    pinecone_region : str = ''
    database_url : str = ''
    rius_api_key : str = ''
    rius_service_name : str = 'swiftdesk-multi-agent'
    enable_nemo : bool = True
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')

    
settings=Settings()