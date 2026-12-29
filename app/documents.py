from dataclasses import dataclass
from pathlib import Path


POLICIES_DIRECTORY = (
    Path(__file__).resolve().parent.parent / "data" / "policies"
)


@dataclass(frozen=True)
class DocumentChunk:
    content: str
    source: str
    section: str


def load_policy_chunks() -> list[DocumentChunk]:
    chunks: list[DocumentChunk] = []

    for file_path in sorted(POLICIES_DIRECTORY.glob("*.md")):
        document = file_path.read_text(encoding="utf-8")
        section = "Introduction"
        lines: list[str] = []

        for line in document.splitlines():
            if line.startswith("## "):
                content = "\n".join(lines).strip()

                if content:
                    chunks.append(
                        DocumentChunk(
                            content=content,
                            source=file_path.name,
                            section=section,
                        )
                    )

                section = line.removeprefix("## ").strip()
                lines = []
            else:
                lines.append(line)

        content = "\n".join(lines).strip()

        if content:
            chunks.append(
                DocumentChunk(
                    content=content,
                    source=file_path.name,
                    section=section,
                )
            )

    return chunks