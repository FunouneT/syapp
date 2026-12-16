import typer
import uvicorn
from syapp.paths import BACKEND_DIR

app = typer.Typer(help = """
syapp run
""")

@app.command("run")
def run_server(
    host: str = typer.Option("127.0.0.1", "--host", help="Host interface to bind to."),
    port: int = typer.Option(8000, "--port", help="Port to bind the server to."),
    reload: bool = typer.Option(False, "--reload", help="Enable auto-reload."),
):
    uvicorn.run(
        "syapp.main:app",
        host=host,
        port=port,
        reload=reload)

if __name__ == "__main__":
    app()
