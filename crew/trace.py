from crewai.events import crewai_event_bus
from crewai.events.types.task_events import TaskCompletedEvent, TaskStartedEvent
from crewai.events.types.tool_usage_events import ToolUsageFinishedEvent, ToolUsageStartedEvent

LAST_TRACE: list[dict] = []

_PREVIEW_LEN = 400

# AgentExecutionStartedEvent/agent_role não vêm populados neste fluxo do CrewAI;
# TaskStartedEvent.task_name é o único campo confiável pra identificar o agente,
# então inferimos pelo início da descrição (fixas em crew/pipeline.py).
_AGENT_BY_TASK_PREFIX = [
    ("Pesquise na documentação", "Pesquisador de Documentação Técnica"),
    ("Escreva uma resposta", "Escritor de Informações Técnicas"),
    ("Revise a resposta", "Revisor de Respostas Técnicas"),
]

_current_agent = {"name": None}


def reset_trace() -> None:
    LAST_TRACE.clear()
    _current_agent["name"] = None


def _preview(value) -> str:
    text = str(value)
    return text if len(text) <= _PREVIEW_LEN else text[:_PREVIEW_LEN] + "..."


def _infer_agent(task_description: str) -> str:
    for prefix, agent in _AGENT_BY_TASK_PREFIX:
        if task_description.startswith(prefix):
            return agent
    return "Agente"


@crewai_event_bus.on(TaskStartedEvent)
def _on_task_started(source, event: TaskStartedEvent) -> None:
    agent = _infer_agent(event.task_name or "")
    _current_agent["name"] = agent
    LAST_TRACE.append({"type": "task_started", "agent": agent, "detail": _preview(event.task_name)})


@crewai_event_bus.on(TaskCompletedEvent)
def _on_task_completed(source, event: TaskCompletedEvent) -> None:
    LAST_TRACE.append({
        "type": "task_completed",
        "agent": _current_agent["name"],
        "detail": _preview(event.output),
    })


@crewai_event_bus.on(ToolUsageStartedEvent)
def _on_tool_started(source, event: ToolUsageStartedEvent) -> None:
    agent = (event.agent_role or "").strip() or _current_agent["name"]
    LAST_TRACE.append({
        "type": "tool_started",
        "agent": agent,
        "tool": event.tool_name,
        "detail": _preview(event.tool_args),
    })


@crewai_event_bus.on(ToolUsageFinishedEvent)
def _on_tool_finished(source, event: ToolUsageFinishedEvent) -> None:
    agent = (event.agent_role or "").strip() or _current_agent["name"]
    LAST_TRACE.append({
        "type": "tool_finished",
        "agent": agent,
        "tool": event.tool_name,
        "detail": _preview(event.output),
    })
