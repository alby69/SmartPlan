from app import create_app

try:
    app = create_app()
    print("Application initialized successfully. ModuleNotFoundError resolved.")
except Exception as e:
    print(f"Error during application initialization: {e}")
    import traceback
    traceback.print_exc()
