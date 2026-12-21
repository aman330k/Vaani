"""Lenses: named output styles. A Lens is just a prompt instruction."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Lens:
    name: str
    instruction: str


BUILTIN_LENSES: dict[str, Lens] = {
    lens.name: lens
    for lens in (
        Lens("plain", "Keep the speaker's wording. Clean text only."),
        Lens("email", "Format as a polite, professional email body. Keep it concise."),
        Lens("slack", "Format as a short, casual chat message."),
        Lens("bullets", "Format as concise bullet points, one idea per bullet."),
        Lens("commit", "Format as a git commit message: imperative subject line under 72 characters, optional body."),
    )
}


def get_lens(name: str) -> Lens:
    """Case-insensitive lookup. 'translate:<language>' builds a Lens on the fly."""
    key = name.strip().lower()
    if key.startswith("translate:"):
        language = key.split(":", 1)[1].strip()
        if not language:
            raise ValueError("translate needs a language, e.g. translate:hindi")
        return Lens(key, f"Translate the text into {language}. Output only the translation.")
    if key in BUILTIN_LENSES:
        return BUILTIN_LENSES[key]
    valid = ", ".join([*BUILTIN_LENSES, "translate:<language>"])
    raise ValueError(f"Unknown lens '{name}'. Valid: {valid}")
