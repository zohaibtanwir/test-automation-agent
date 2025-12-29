"""File writer for generated code."""

from pathlib import Path
from typing import Any

import structlog

from test_automation_agent.generator.models import GeneratedFile
from test_automation_agent.git.models import FileChange, FileChangeType

logger = structlog.get_logger(__name__)


class FileWriterError(Exception):
    """Base exception for file writer errors."""

    pass


class FileWriter:
    """Writes generated files to the repository."""

    def __init__(self, base_path: Path | str) -> None:
        """Initialize file writer.

        Args:
            base_path: Base path for writing files (repository root)
        """
        self._base_path = Path(base_path)
        self._log = logger.bind(component="file_writer")

    def convert_generated_files(
        self,
        files: list[GeneratedFile],
    ) -> list[FileChange]:
        """Convert GeneratedFiles to FileChanges.

        Args:
            files: List of generated files

        Returns:
            List of file changes ready for Git operations
        """
        changes = []

        for gen_file in files:
            change_type = FileChangeType.MODIFIED
            if gen_file.change_type.value == "new":
                change_type = FileChangeType.ADDED
            elif gen_file.change_type.value == "deleted":
                change_type = FileChangeType.DELETED

            change = FileChange(
                path=gen_file.path,
                content=gen_file.content,
                change_type=change_type,
                description=gen_file.description,
            )
            changes.append(change)

        return changes

    def write_files(
        self,
        files: list[FileChange],
        dry_run: bool = False,
    ) -> list[dict[str, Any]]:
        """Write files to the repository.

        Args:
            files: List of file changes to write
            dry_run: If True, don't actually write files

        Returns:
            List of write results

        Raises:
            FileWriterError: If writing fails
        """
        results = []

        for file_change in files:
            try:
                file_path = self._base_path / file_change.path
                result: dict[str, Any] = {
                    "path": file_change.path,
                    "full_path": str(file_path),
                    "change_type": file_change.change_type.value,
                    "success": True,
                }

                if not dry_run:
                    if file_change.change_type == FileChangeType.DELETED:
                        if file_path.exists():
                            file_path.unlink()
                            self._log.debug("file_deleted", path=file_change.path)
                        else:
                            result["skipped"] = True
                            result["reason"] = "File does not exist"
                    else:
                        # Create parent directories
                        file_path.parent.mkdir(parents=True, exist_ok=True)

                        # Write content
                        file_path.write_text(file_change.content, encoding="utf-8")

                        result["size"] = len(file_change.content)
                        self._log.debug(
                            "file_written",
                            path=file_change.path,
                            size=result["size"],
                        )
                else:
                    result["dry_run"] = True

                results.append(result)

            except Exception as e:
                self._log.error(
                    "file_write_failed",
                    path=file_change.path,
                    error=str(e),
                )
                results.append({
                    "path": file_change.path,
                    "success": False,
                    "error": str(e),
                })

        successful = sum(1 for r in results if r.get("success", False))
        self._log.info(
            "files_written",
            total=len(files),
            successful=successful,
            dry_run=dry_run,
        )

        return results

    def validate_paths(self, files: list[FileChange]) -> list[dict[str, Any]]:
        """Validate file paths before writing.

        Args:
            files: List of file changes

        Returns:
            List of validation results
        """
        results = []

        for file_change in files:
            validation: dict[str, Any] = {
                "path": file_change.path,
                "valid": True,
                "issues": [],
            }

            # Check for path traversal
            try:
                full_path = (self._base_path / file_change.path).resolve()
                if not str(full_path).startswith(str(self._base_path.resolve())):
                    validation["valid"] = False
                    validation["issues"].append("Path traversal detected")
            except Exception as e:
                validation["valid"] = False
                validation["issues"].append(f"Invalid path: {e}")

            # Check for dangerous paths
            dangerous_patterns = [
                ".git/",
                "../",
                "node_modules/",
                "__pycache__/",
                ".env",
                "secrets",
            ]
            for pattern in dangerous_patterns:
                if pattern in file_change.path.lower():
                    validation["valid"] = False
                    validation["issues"].append(f"Dangerous path pattern: {pattern}")

            # Check file extension
            allowed_extensions = {
                ".ts", ".tsx", ".js", ".jsx", ".json",
                ".yaml", ".yml", ".py", ".md", ".txt",
            }
            suffix = Path(file_change.path).suffix.lower()
            if suffix and suffix not in allowed_extensions:
                validation["issues"].append(f"Unusual file extension: {suffix}")

            results.append(validation)

        return results

    def get_existing_content(self, path: str) -> str | None:
        """Get existing content of a file if it exists.

        Args:
            path: Relative file path

        Returns:
            File content or None if file doesn't exist
        """
        file_path = self._base_path / path
        if file_path.exists():
            try:
                return file_path.read_text(encoding="utf-8")
            except Exception:
                return None
        return None

    def backup_files(
        self,
        paths: list[str],
        backup_suffix: str = ".bak",
    ) -> list[str]:
        """Create backups of existing files.

        Args:
            paths: List of file paths to backup
            backup_suffix: Suffix for backup files

        Returns:
            List of created backup paths
        """
        backed_up = []

        for path in paths:
            file_path = self._base_path / path
            if file_path.exists():
                backup_path = file_path.with_suffix(file_path.suffix + backup_suffix)
                try:
                    backup_path.write_text(
                        file_path.read_text(encoding="utf-8"),
                        encoding="utf-8",
                    )
                    backed_up.append(str(backup_path))
                    self._log.debug("file_backed_up", path=path, backup=str(backup_path))
                except Exception as e:
                    self._log.warning(
                        "backup_failed",
                        path=path,
                        error=str(e),
                    )

        return backed_up
