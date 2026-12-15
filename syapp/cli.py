import typer
import uvicorn

app = typer.Typer(help = """
python cli.py run_server
python cli.py db_create
""")

@app.command()
def run_server(
    host: str = typer.Option("127.0.0.1", "--host", help="Host interface to bind to."),
    port: int = typer.Option(8000, "--port", help="Port to bind the server to."),
    reload: bool = typer.Option(False, "--reload", help="Enable auto-reload."),
):
    uvicorn.run("syapp.main:app", host=host, port=port, reload=reload)

if __name__ == "__main__":
    app()
