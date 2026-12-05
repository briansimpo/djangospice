from pathlib import Path


class ResultMixin:
    """Normalize generator outputs and combine multi-generator results."""

    @staticmethod
    def _normalize_result(generator, result):
        if isinstance(result, dict):
            if "files" not in result:
                raise ValueError(
                    f"Generator '{generator}' did not return a 'files' key."
                )
            return result

        if isinstance(result, (str, Path)):
            return {"files": [str(result)]}

        if isinstance(result, (list, tuple)):
            return {"files": [str(path) for path in result]}

        raise TypeError(
            f"Generator '{generator}' returned an unsupported result: "
            f"{type(result).__name__}"
        )

    @staticmethod
    def _combine_results(*results):
        files = []

        for result in results:
            files.extend(result.get("files", []))

        return {
            "files": files,
            "results": list(results),
        }
