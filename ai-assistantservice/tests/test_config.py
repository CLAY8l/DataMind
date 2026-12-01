from app.config import settings

print("Application: ", settings.app_name)
print("Version: ", settings.app_version)
print("Debug: ", settings.debug)

print("Ollama Base URL: ", settings.ollama_base_url)
print("Ollama Model: ", settings.ollama_model)

print("Max Upload Size (MB): ", settings.max_upload_size_mb, "MB")
print("Data Directory: ", settings.data_dir)