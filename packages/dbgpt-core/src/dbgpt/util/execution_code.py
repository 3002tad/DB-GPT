"""Extract executable blocks from an Agent answer, excluding reasoning/output."""

import re
from typing import List, Tuple

from .code_utils import UNKNOWN, infer_lang

_FENCE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})([^`~]*)$")
_THINK = re.compile(r"^\s*<(think|thinking|analysis)>", re.IGNORECASE)
_LANGUAGES = {
    "python": "python",
    "python3": "python",
    "py": "python",
    "bash": "bash",
    "sh": "sh",
    "shell": "shell",
}


def extract_execution_code(answer: str) -> List[Tuple[str, str]]:
    """Keep native Python/shell execution; never execute reasoning or sample output.

    A longer visualization fence may contain ordinary code fences. Matching its
    closing delimiter before parsing the answer prevents those examples from
    becoming actions. Explicit executable blocks take precedence over unlabelled
    output blocks; bare/unlabelled code still supports native language inference.
    """
    blocks: List[Tuple[str, str]] = []
    plain: List[str] = []
    fence = None
    language = ""
    body: List[str] = []
    thinking = None
    saw_fence = False
    for line in answer.splitlines():
        if fence:
            closing = rf"^[ \t]{{0,3}}{re.escape(fence[0])}{{{len(fence)},}}[ \t]*$"
            if re.fullmatch(closing, line):
                if language != "vis-thinking":
                    blocks.append((language, "\n".join(body)))
                fence = None
                body = []
            elif language != "vis-thinking":
                body.append(line)
            continue
        match = _THINK.match(line) if not thinking else None
        if match:
            thinking = match.group(1)
        if thinking:
            end = re.search(rf"</{thinking}>", line, re.IGNORECASE)
            if not end:
                continue
            line = line[end.end() :]
            thinking = None
        opening = _FENCE.fullmatch(line)
        if opening:
            fence = opening.group(1)
            info = opening.group(2).strip().lower()
            language = info.split()[0] if info else ""
            saw_fence = saw_fence or language != "vis-thinking"
        else:
            plain.append(line)
    if fence and language != "vis-thinking":
        raise ValueError("Incomplete code fence. Return one complete Python/sh block.")

    executable = [
        (_LANGUAGES[lang], code)
        for lang, code in blocks
        if lang in _LANGUAGES and code.strip()
    ]
    if executable:
        return executable
    candidates = [code for lang, code in blocks if not lang and code.strip()]
    if not saw_fence:
        candidates = ["\n".join(plain).strip()]
    return [
        (lang, code)
        for code in candidates
        if code and (lang := infer_lang(code)) != UNKNOWN
    ]
