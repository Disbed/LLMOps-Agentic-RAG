import threading

from crewai import LLM, Agent, Crew, Process, Task
from tracking import experiment_tracker
from app.config import settings
from crew.prompt_loader import get_active_config
from crew import tools
from crew.tools import buscar_documentacao


def build_agent(name: str, llm: LLM, tools: list | None = None) -> Agent:
    _version, config, system_prompt = get_active_config(name)
    return Agent(
        role=config["role"],
        goal=config["goal"],
        backstory=f"{config['backstory']}\n\n{system_prompt}",
        tools=tools or [],
        llm=llm,
        verbose=True,
    )


pipeline_lock = threading.Lock()


def _build_pipeline() -> None:
    global llm, researcher, writer, reviewer
    global research_task, write_task, review_task
    global research_crew, writing_crew

    llm = LLM(model=settings.gemini_model, temperature=settings.temperature)

    researcher = build_agent("researcher", llm, tools=[buscar_documentacao])
    writer = build_agent("writer", llm)
    reviewer = build_agent("reviewer", llm)

    research_task = Task(
        description=(
            "Pesquise na documentação técnica indexada trechos relevantes para responder "
            "à seguinte pergunta do usuário: {question}"
        ),
        expected_output=(
            "Um resumo do problema do usuário, os trechos mais relevantes encontrados "
            "(com a fonte de cada um) e uma explicação de por que cada trecho é relevante."
        ),
        agent=researcher,
    )

    write_task = Task(
        description=(
            "Escreva uma resposta completa e didática para a pergunta do usuário: {question}\n\n"
            "Feedback da revisão anterior, leve em conta se houver problemas apontados: {feedback}"
        ),
        expected_output=(
            "Resposta em Markdown, completa e didática, baseada exclusivamente no material "
            "trazido pelo pesquisador."
        ),
        agent=writer,
        context=[research_task],
    )

    review_task = Task(
        description=(
            "Revise a resposta escrita para a pergunta do usuário: {question}. Compare com "
            "os trechos de documentação recuperados e aponte falhas, se houver."
        ),
        expected_output=(
            "STATUS: APROVADO (sem alterações), ou STATUS: REVISÃO NECESSÁRIA seguido da "
            "lista de problemas encontrados."
        ),
        agent=reviewer,
        context=[research_task, write_task],
    )

    research_crew = Crew(agents=[researcher], tasks=[research_task], process=Process.sequential)
    writing_crew = Crew(agents=[writer, reviewer], tasks=[write_task, review_task], process=Process.sequential)


def reload_pipeline() -> None:
    """Reconstrói agents/tasks/crews com os valores atuais de `settings`.

    Necessário porque os objetos do CrewAI guardam role/goal/backstory/llm já
    resolvidos na criação - mudar `settings` sozinho não afeta quem já existe.
    """
    with pipeline_lock:
        _build_pipeline()


_build_pipeline()


def answer_question(question: str) -> dict:
    with pipeline_lock:
        research_crew.kickoff(inputs={"question": question})
        retrieved_contexts = list(tools._last_contexts)

        feedback = "Nenhuma - esta é a primeira tentativa."
        draft = ""
        verdict = ""
        approved = False
        iteration = 0

        for iteration in range(1, settings.max_review_iterations + 1):
            writing_crew.kickoff(inputs={"question": question, "feedback": feedback})
            draft = write_task.output.raw
            verdict = review_task.output.raw

            if "STATUS: APROVADO" in verdict:
                approved = True
                break

            feedback = verdict
        result = {
            "answer": draft,
            "approved": approved,
            "iterations": iteration,
            "last_review": verdict,
            "retrieved_contexts": retrieved_contexts,
        }
        experiment_tracker.log_experiment(question, result, usage_metrics=writing_crew.usage_metrics)
    return result
