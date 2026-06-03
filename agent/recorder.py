from dataclasses import dataclass, field


@dataclass
class Step:
    action: str
    screenshot_path: str


@dataclass
class PageRecord:
    url: str
    title: str
    description: str
    screenshot_path: str
    how_to_use: str = ""
    qa_notes: str = ""
    steps: list[Step] = field(default_factory=list)
