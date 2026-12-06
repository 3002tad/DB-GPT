"""Separate rendered reasoning from the answer consumed by native protocols."""

import re


def answer_content(text: str) -> str:
    """Remove reasoning wrappers without touching markers inside answer code/JSON.

    Visualization fences can contain ordinary three-backtick examples. An
    unfinished reasoning block has no final answer and is discarded.
    """
    result = []
    fence = None
    reasoning = False
    xml_tag = None
    for line in (text or "").splitlines():
        if fence:
            if re.fullmatch(rf"\s*{re.escape(fence[0])}{{{len(fence)},}}\s*", line):
                if not reasoning:
                    result.append(line)
                fence = None
                reasoning = False
            elif not reasoning:
                result.append(line)
            continue
        if not xml_tag:
            opening = re.match(r"^\s*<(think|thinking|analysis)>", line, re.I)
            if opening:
                xml_tag = opening.group(1)
        if xml_tag:
            close = re.search(rf"</{xml_tag}>", line, re.I)
            if not close:
                continue
            line = line[close.end() :]
            xml_tag = None
        opening = re.fullmatch(r"[ \t]{0,3}(`{3,}|~{3,})([^`~]*)", line)
        if opening:
            fence = opening.group(1)
            reasoning = opening.group(2).strip().lower() == "vis-thinking"
        if not reasoning:
            result.append(line)
    return "\n".join(result).strip()


def verification_verdict(text: str) -> bool:
    """Read an explicit final boolean; never infer a verdict from reasoning."""
    answer = answer_content(text)
    fenced = re.fullmatch(
        r"(?P<fence>`{3,}|~{3,})(?:text|plaintext|json|python)?\s*\n"
        r"(?P<body>.*?)\n(?P=fence)",
        answer,
        re.I | re.S,
    )
    if fenced:
        answer = fenced.group("body").strip()
    verdict = re.match(r"^(true|false)\b(?=$|[\s.,:;!])", answer, re.I)
    if not verdict:
        raise ValueError("Verification response needs a final True or False verdict.")
    return verdict.group(1).lower() == "true"
