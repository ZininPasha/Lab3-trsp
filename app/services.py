from dataclasses import dataclass


@dataclass(frozen=True)
class Issue:
    code: str
    severity: str
    message: str
    hint: str | None = None


def validate_diagram(lifelines: list, messages: list) -> list[Issue]:
    if not lifelines:
        return [
            Issue(
                code="NO_LIFELINES",
                severity="error",
                message="В диаграмме нет ни одного участника",
                hint="Добавьте хотя бы одного участника",
            )
        ]

    issues: list[Issue] = []
    names = [lifeline.name for lifeline in lifelines]
    if len(lifelines) == 1:
        issues.append(
            Issue(
                code="SINGLE_LIFELINE",
                severity="warning",
                message="В диаграмме только один участник",
                hint="Для сценария обычно нужны два и более участника",
            )
        )
    if len(set(names)) != len(names):
        issues.append(
            Issue(
                code="DUPLICATE_LIFELINE",
                severity="error",
                message="Имена участников повторяются",
                hint="Сделайте имена участников уникальными",
            )
        )

    known_ids = {lifeline.id for lifeline in lifelines}
    for message in messages:
        if (
            message.source_lifeline_id not in known_ids
            or message.target_lifeline_id not in known_ids
        ):
            issues.append(
                Issue(
                    code="DANGLING_MESSAGE",
                    severity="error",
                    message=f"Сообщение {message.seq} ссылается на отсутствующего участника",
                    hint="Проверьте source_lifeline_id и target_lifeline_id",
                )
            )
        if message.source_lifeline_id == message.target_lifeline_id:
            issues.append(
                Issue(
                    code="SELF_MESSAGE",
                    severity="warning",
                    message=f"Сообщение {message.seq} отправлено участнику самому себе",
                    hint="В UML self-сообщение допустимо, но проверьте сценарий",
                )
            )

    seqs = [message.seq for message in messages]
    if len(set(seqs)) != len(seqs):
        issues.append(
            Issue(
                code="DUPLICATE_SEQ",
                severity="error",
                message="Номера сообщений повторяются",
                hint="Пронумеруйте сообщения без повторов",
            )
        )
    if seqs and sorted(seqs) != list(range(1, len(messages) + 1)):
        issues.append(
            Issue(
                code="ORDER_GAP",
                severity="error",
                message="Сообщения не упорядочены по номеру",
                hint="Номера должны идти подряд, начиная с 1",
            )
        )
    if messages and not any(message.kind == "return" for message in messages):
        issues.append(
            Issue(
                code="NO_RETURNS",
                severity="warning",
                message="У вызовов нет возвратов",
                hint="Добавьте сообщения типа return",
            )
        )

    return issues


def render_plantuml(diagram, lifelines: list, messages: list) -> str:
    ordered = sorted(lifelines, key=lambda lifeline: (lifeline.position, lifeline.id))
    aliases = {lifeline.id: f"L{lifeline.id}" for lifeline in ordered}
    lines = ["@startuml", f"title {diagram.title}"]
    for lifeline in ordered:
        lines.append(f'{lifeline.kind} "{lifeline.name}" as {aliases[lifeline.id]}')
    for message in sorted(messages, key=lambda item: item.seq):
        source = aliases.get(message.source_lifeline_id)
        target = aliases.get(message.target_lifeline_id)
        if source is None or target is None:
            continue
        arrow = {"return": "-->", "async": "->>"}.get(message.kind, "->")
        text = f"[{message.condition}] {message.text}" if message.condition else message.text
        lines.append(f"{source} {arrow} {target}: {text}")
    lines.append("@enduml")
    return "\n".join(lines) + "\n"
