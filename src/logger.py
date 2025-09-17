import os
import logfire


def configure_logger():
    logfire.configure(
        service_name="turbo torob",
        token=os.getenv("LOGFIRE_TOKEN"),
        environment=os.getenv("LOGFIRE_ENV", "local"),
    )
