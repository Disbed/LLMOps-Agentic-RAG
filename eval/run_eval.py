from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_google_genai import ChatGoogleGenerativeAI
from ragas import EvaluationDataset, SingleTurnSample, evaluate
from ragas.embeddings import LangchainEmbeddingsWrapper
from ragas.llms import LangchainLLMWrapper
from ragas.metrics import ContextPrecision, Faithfulness, ResponseGroundedness, ResponseRelevancy
from ragas.run_config import RunConfig

from app.config import settings
from crew import tools
from crew.pipeline import answer_question
from eval.dataset import TEST_CASES

FAILURE_THRESHOLD = 0.5

# ContextPrecision faz uma chamada ao juiz por trecho recuperado (sequencial).
# Usar só os 2 mais relevantes (em vez do top_k=4 da aplicação) corta essa
# métrica de 4 para 2 chamadas por pergunta, sem alterar o RAG em produção.
EVAL_CONTEXT_LIMIT = 2


def build_dataset() -> EvaluationDataset:
    samples = []
    for case in TEST_CASES:
        result = answer_question(case["question"])
        samples.append(
            SingleTurnSample(
                user_input=case["question"],
                response=result["answer"],
                retrieved_contexts=list(tools._last_contexts)[:EVAL_CONTEXT_LIMIT],
                reference=case["reference"],
            )
        )
    return EvaluationDataset(samples=samples)


def run() -> None:
    judge_llm = LangchainLLMWrapper(
        ChatGoogleGenerativeAI(
            model=settings.gemini_judge,
            google_api_key=settings.gemini_api_key,
        )
    )
    judge_embeddings = LangchainEmbeddingsWrapper(HuggingFaceEmbeddings(model_name=settings.embedding_model))

    dataset = build_dataset()
    result = evaluate(
        dataset,
        # strictness=1: o Gemini não aceita "multiple candidates" numa única
        # chamada (diferente da OpenAI, que é o default de ragas para essa métrica).
        metrics=[Faithfulness(), ResponseRelevancy(strictness=1), ResponseGroundedness(), ContextPrecision()],
        llm=judge_llm,
        embeddings=judge_embeddings,
        # max_workers=4 é o nível que não sobrecarrega Faithfulness/Groundedness
        # (2 chamadas sequenciais cada); combinado ao EVAL_CONTEXT_LIMIT=2, o
        # ContextPrecision também fica leve o suficiente pra não estourar aqui.
        run_config=RunConfig(max_workers=4, max_wait=30, timeout=300),
    )

    df = result.to_pandas()
    df.to_csv("eval/report.csv", index=False)

    print(df)
    print()
    print("=== Casos de falha (alguma métrica < {:.1f}, NaN ignorado) ===".format(FAILURE_THRESHOLD))
    score_columns = [c for c in df.columns if c not in ("user_input", "response", "retrieved_contexts", "reference")]
    failures = df[df[score_columns].lt(FAILURE_THRESHOLD).any(axis=1)]
    if failures.empty:
        print("Nenhum caso abaixo do limiar.")
    else:
        print(failures[["user_input", *score_columns]])


if __name__ == "__main__":
    run()
