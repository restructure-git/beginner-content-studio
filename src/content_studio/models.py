"""Dataclass models for both halves of this prototype:

- "package" models mirror the ``content-package`` format produced by
  ``deeptutor-network-academy``'s ``book_agent`` (read-only input here --
  this repo never writes back to it).
- "script"/"storyboard"/"report" models are this repo's own output schema
  (schema_version: 1), described in full in the README.

Plain ``dataclasses`` + a handful of small ``from_dict``/``to_dict`` helpers
are used instead of Pydantic to keep the dependency footprint at just
PyYAML, matching the source project's own minimal-dependency approach.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

# ---------------------------------------------------------------------------
# content-package input models (read-only)
# ---------------------------------------------------------------------------


@dataclass
class PackageManifest:
    project: str
    version: int
    generated_at: str
    language: str
    chapters: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PackageManifest":
        return cls(
            project=str(data.get("project", "")),
            version=int(data.get("version", 1)),
            generated_at=str(data.get("generated_at", "")),
            language=str(data.get("language", "")),
            chapters=list(data.get("chapters", []) or []),
        )


@dataclass
class GlossaryTerm:
    term: str
    reading: str = ""
    short_definition: str = ""
    first_chapter: str = ""
    aliases: list[str] = field(default_factory=list)
    avoid: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "GlossaryTerm":
        return cls(
            term=str(data.get("term", "")),
            reading=str(data.get("reading", "")),
            short_definition=str(data.get("short_definition", "")),
            first_chapter=str(data.get("first_chapter", "")),
            aliases=list(data.get("aliases", []) or []),
            avoid=list(data.get("avoid", []) or []),
        )


@dataclass
class Claim:
    id: str
    text: str
    source: str

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Claim":
        return cls(id=str(data.get("id", "")), text=str(data.get("text", "")), source=str(data.get("source", "")))


@dataclass
class VisualSpec:
    id: str
    type: str
    chapter: str
    caption: str = ""
    status: str = ""

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "VisualSpec":
        return cls(
            id=str(data.get("id", "")),
            type=str(data.get("type", "")),
            chapter=str(data.get("chapter", "")),
            caption=str(data.get("caption", "")),
            status=str(data.get("status", "")),
        )


@dataclass
class PackageSection:
    id: str
    title: str
    explanation: str
    key_terms: list[str] = field(default_factory=list)
    misconceptions: list[str] = field(default_factory=list)
    visual_refs: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PackageSection":
        return cls(
            id=str(data.get("id", "")),
            title=str(data.get("title", "")),
            explanation=str(data.get("explanation", "")),
            key_terms=list(data.get("key_terms", []) or []),
            misconceptions=list(data.get("misconceptions", []) or []),
            visual_refs=list(data.get("visual_refs", []) or []),
        )


@dataclass
class PackageChapter:
    id: str
    title: str
    learning_goal: list[str] = field(default_factory=list)
    core_message: str = ""
    sections: list[PackageSection] = field(default_factory=list)
    summary: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PackageChapter":
        return cls(
            id=str(data.get("id", "")),
            title=str(data.get("title", "")),
            learning_goal=list(data.get("learning_goal", []) or []),
            core_message=str(data.get("core_message", "")),
            sections=[PackageSection.from_dict(s) for s in data.get("sections", []) or []],
            summary=list(data.get("summary", []) or []),
        )


@dataclass
class ContentPackage:
    """Everything this repo needs from one ``content-package`` for a single
    chapter: the whole manifest/glossary/claims/visual-specs (small enough
    to load in full), plus the one chapter actually being scripted."""

    manifest: PackageManifest
    glossary: list[GlossaryTerm]
    claims: list[Claim]
    visuals: list[VisualSpec]
    chapter: PackageChapter
    source_dir: str  # the --package path this was loaded from, for the report

    def claim_by_id(self, claim_id: str) -> Optional[Claim]:
        return next((c for c in self.claims if c.id == claim_id), None)

    def visual_by_id(self, visual_id: str) -> Optional[VisualSpec]:
        return next((v for v in self.visuals if v.id == visual_id), None)

    def chapter_visuals(self) -> list[VisualSpec]:
        return [v for v in self.visuals if v.chapter == self.chapter.id]

    def chapter_claims(self) -> list[Claim]:
        # A claim "belongs" to this chapter if its text appears verbatim
        # inside one of the chapter's own section explanations -- the same
        # text book_agent split the claim from. PackageChapter doesn't carry
        # its source filenames directly, so this text-containment check is
        # the only link available without re-reading the source project.
        explanations = [s.explanation for s in self.chapter.sections]
        return [c for c in self.claims if any(c.text in expl for expl in explanations)]


# ---------------------------------------------------------------------------
# Output: long video script
# ---------------------------------------------------------------------------


@dataclass
class LongScriptMetadata:
    content_id: str
    title: str
    audience: str
    language: str
    estimated_duration_seconds: int
    tone: str
    source_chapter: str


@dataclass
class LongScriptScene:
    id: str
    role: str
    estimated_duration_seconds: int
    visual_intent: str
    narration: str
    on_screen_text: list[str] = field(default_factory=list)
    key_terms: list[str] = field(default_factory=list)
    source_refs: list[str] = field(default_factory=list)
    needs_review: bool = False
    review_notes: list[str] = field(default_factory=list)


@dataclass
class LongVideoScript:
    metadata: LongScriptMetadata
    learning_goal: list[str]
    core_message: str
    scenes: list[LongScriptScene]
    recap: list[str]
    next_question: str
    schema_version: int = 1


# ---------------------------------------------------------------------------
# Output: short video script
# ---------------------------------------------------------------------------


@dataclass
class ShortScriptMetadata:
    content_id: str
    title: str
    estimated_duration_seconds: int
    aspect_ratio: str
    source_chapter: str


@dataclass
class ShortScriptHook:
    narration: str
    on_screen_text: str


@dataclass
class ShortScriptBeat:
    id: str
    duration_seconds: int
    narration: str
    visual_intent: str
    needs_review: bool = False
    review_notes: list[str] = field(default_factory=list)


@dataclass
class ShortScriptRecap:
    narration: str
    on_screen_text: str


@dataclass
class ShortVideoScript:
    metadata: ShortScriptMetadata
    hook: ShortScriptHook
    beats: list[ShortScriptBeat]
    recap: ShortScriptRecap
    schema_version: int = 1


# ---------------------------------------------------------------------------
# Output: storyboard
# ---------------------------------------------------------------------------


@dataclass
class StoryboardVisualSource:
    type: str  # "generated" | "content-package"
    reference: Optional[str] = None


@dataclass
class StoryboardFrame:
    id: str
    scene_id: str
    duration_seconds: int
    shot_type: str
    background: str
    subjects: list[str]
    action: str
    narration_ref: str
    visual_source: StoryboardVisualSource
    on_screen_text: list[str] = field(default_factory=list)
    transition: str = "cut"


@dataclass
class Storyboard:
    frames: list[StoryboardFrame]
    source_script: str = "long-video-script.yaml"
    schema_version: int = 1


# ---------------------------------------------------------------------------
# Output: generation report
# ---------------------------------------------------------------------------


@dataclass
class ContentPackageGap:
    field: str
    reason: str
    recommendation: str


@dataclass
class GenerationReport:
    status: str  # "success" | "failed"
    source_package: str
    source_chapter: str
    model: str
    generated_files: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    validation_errors: list[str] = field(default_factory=list)
    content_package_gaps: list[ContentPackageGap] = field(default_factory=list)
