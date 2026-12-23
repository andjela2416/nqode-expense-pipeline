import sys

from pipeline.domain.errors import PipelineError
from pipeline.inputs.path_prompts import ask_for_paths
from pipeline.outputs.console import PipelineConsole
from pipeline.runner import run_pipeline
from pipeline.settings.environment import load_environment


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    console = PipelineConsole()
    try:
        environment = load_environment()
        run_pipeline(ask_for_paths(), environment, console)
    except PipelineError as error:
        console.show_error(str(error))
        return 1
    except EOFError:
        console.show_error("No input was given. Press Enter to accept the default paths.")
        return 1
    except KeyboardInterrupt:
        console.show_error("Stopped. Results so far are saved, run the pipeline to continue.")
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
